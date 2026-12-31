"""
Network client that composes/transmits Open Financial Exchange (OFX) requests,
and receives OFX responses in reply.  A basic CLI utility is included.

To use, create an OFXClient instance configured with OFX connection parameters:
server URL, OFX protocol version, financial institution identifiers, client
identifiers, etc.

``config/fi.cfg`` contains a database of these parameters, most conveniently
accessed via ``scripts/ofxget.py``.

Using the configured ``OFXClient`` instance, make a request by calling the
relevant method, e.g. ``OFXClient.request_statements()``.  Provide the password
as the first positional argument; any remaining positional arguments are parsed
as requests.  Simple data containers for each statement (``StmtRq``,
``CcStmtRq``, etc.) are provided for this purpose.  Options follow as keyword
arguments.

For example:

>>> import datetime; import ofxtools
>>> from ofxtools.Client import OFXClient, StmtRq, CcStmtEndRq
>>> client = OFXClient("https://ofx.chase.com", userid="MoMoney",
...                    org="B1", fid="10898",
...                    version=220, prettyprint=True,
...                    bankid="111000614")
>>> dtstart = datetime.datetime(2015, 1, 1, tzinfo=ofxtools.UTC)
>>> dtend = datetime.datetime(2015, 1, 31, tzinfo=ofxtools.UTC)
>>> s0 = StmtRq(acctid="1", accttype="CHECKING", dtstart=dtstart, dtend=dtend)
>>> s1 = StmtRq(acctid="2", accttype="SAVINGS", dtstart=dtstart, dtend=dtend)
>>> c0 = CcStmtEndRq(acctid="3", dtstart=dtstart, dtend=dtend)
>>> response = client.request_statements("t0ps3kr1t", s0, s1, c0)
"""

from __future__ import annotations

__all__ = [
    "AUTH_PLACEHOLDER",
    "StmtRq",
    "CcStmtRq",
    "InvStmtRq",
    "StmtEndRq",
    "CcStmtEndRq",
    "OFXClient",
    "wrap_stmtrq",
]


# stdlib imports
import datetime
import http.cookiejar
import logging
import re
import urllib.request as urllib_request
import uuid
from collections.abc import Iterable
from io import BytesIO
from typing import (
    TYPE_CHECKING,
    Any,
    BinaryIO,
    NamedTuple,
    TypeVar,
    cast,
)

# 3rd party libs
if TYPE_CHECKING:
    import requests

    USE_REQUESTS: bool
else:
    try:
        import requests

        USE_REQUESTS = True
    except ImportError:
        USE_REQUESTS = False


# local imports
from ofxtools.config import DATADIR
from ofxtools.header import make_header
from ofxtools.models import ACCTINFORQ, ACCTINFOTRNRQ
from ofxtools.models.bank import (
    BANKACCTFROM,
    BANKMSGSET,
    BANKMSGSRQV1,
    CCACCTFROM,
    CCSTMTENDRQ,
    CCSTMTENDTRNRQ,
    CCSTMTRQ,
    CCSTMTTRNRQ,
    CREDITCARDMSGSET,
    CREDITCARDMSGSRQV1,
    INCTRAN,
    STMTENDRQ,
    STMTENDTRNRQ,
    STMTRQ,
    STMTTRNRQ,
)
from ofxtools.models.bank.stmt import AcctType
from ofxtools.models.invest import (
    INCPOS,
    INVACCTFROM,
    INVSTMTMSGSET,
    INVSTMTMSGSRQV1,
    INVSTMTRQ,
    INVSTMTTRNRQ,
)
from ofxtools.models.ofx import OFX
from ofxtools.models.profile import (
    PROFMSGSRQV1,
    PROFRQ,
    PROFTRNRQ,
    PROFTRNRS,
)
from ofxtools.models.signon import FI, SIGNONMSGSRQV1, SONRQ
from ofxtools.models.signup import SIGNUPMSGSRQV1
from ofxtools.models.tax1099 import (
    TAX1099MSGSRQV1,
    TAX1099RQ,
    TAX1099TRNRQ,
)
from ofxtools.Parser import OFXTree
from ofxtools.utils import UTC, override
from ofxtools.writer import serialize

AUTH_PLACEHOLDER = f"{'anonymous':0<32}"


logger = logging.getLogger(__name__)

# Elements whose text is secret: passwords, session keys and tokens, the
# answers to security questions, and other credentials.
_SECRET_ELEMENTS = (
    "USERPASS",
    "NEWUSERPASS",
    "USERKEY",
    "AUTHTOKEN",
    "ACCESSKEY",
    "ACCESSTOKEN",
    "USERCRED1",
    "USERCRED2",
    "MFAPHRASEA",
)
# An element's opening tag, then its text: up to the next tag, which in SGML
# OFX needn't be its closing tag.  Whitespace before that tag isn't text.
_SECRET_TEXT = re.compile(
    rf"(<(?:{'|'.join(_SECRET_ELEMENTS)})>)[^<]*?(\s*)(?=<|\Z)", re.IGNORECASE
)


def _redact(ofx: str) -> str:
    """Return serialized OFX for logging, with the text of secret elements hidden."""
    return _SECRET_TEXT.sub(r"\1***\2", ofx)


# Statement request data containers
# Pass instances of these containers as args to OFXClient.request_statement()
class StmtRq(NamedTuple):
    """
    Parameters of a bank statement request
    """

    acctid: str
    accttype: AcctType
    dtstart: datetime.datetime | None = None
    dtend: datetime.datetime | None = None
    inctran: bool = True


class CcStmtRq(NamedTuple):
    """
    Parameters of a credit card statement request
    """

    acctid: str
    dtstart: datetime.datetime | None = None
    dtend: datetime.datetime | None = None
    inctran: bool = True


class InvStmtRq(NamedTuple):
    """
    Parameters of an investment account statement request
    """

    acctid: str
    dtstart: datetime.datetime | None = None
    dtend: datetime.datetime | None = None
    dtasof: datetime.datetime | None = None
    inctran: bool = True
    incoo: bool = False
    incpos: bool = True
    incbal: bool = True


class StmtEndRq(NamedTuple):
    """
    Parameters of a bank statement ending balance request
    """

    acctid: str
    accttype: AcctType
    dtstart: datetime.datetime | None = None
    dtend: datetime.datetime | None = None


class CcStmtEndRq(NamedTuple):
    """
    Parameters of a credit card statement ending balance request
    """

    acctid: str
    dtstart: datetime.datetime | None = None
    dtend: datetime.datetime | None = None


# TYPE ALIASES
RequestParam = StmtRq | CcStmtRq | InvStmtRq | StmtEndRq | CcStmtEndRq
Request = STMTRQ | CCSTMTRQ | INVSTMTRQ | STMTENDRQ | CCSTMTENDRQ
TrnRequest = STMTTRNRQ | CCSTMTTRNRQ | INVSTMTTRNRQ | STMTENDTRNRQ | CCSTMTENDTRNRQ
Message = BANKMSGSRQV1 | CREDITCARDMSGSRQV1 | INVSTMTMSGSRQV1


class OFXClient:
    """
    OFX client that composes, transmits, and receives OFX messages.

    Configure an instance with the server URL and financial-institution
    parameters (``org``, ``fid``, ``version``, etc.), then call request
    methods such as ``request_statements()`` or ``request_profile()`` to
    retrieve data.  Each request method returns a file-like object containing
    the raw OFX response, which can be passed directly to ``OFXTree.parse()``.

    Statement requests are described by lightweight named-tuple containers:
    ``StmtRq``, ``CcStmtRq``, ``InvStmtRq``, ``StmtEndRq``, ``CcStmtEndRq``.

    Example::

        from ofxtools.Client import OFXClient, StmtRq
        import ofxtools.utils

        client = OFXClient(
            "https://ofx.example.com",
            userid="jsmith",
            org="MYBANK",
            fid="12345",
            version=220,
            bankid="111000614",
        )
        import datetime
        dtstart = datetime.datetime(2024, 1, 1, tzinfo=ofxtools.UTC)
        rq = StmtRq(acctid="123456789", accttype="CHECKING", dtstart=dtstart)
        response = client.request_statements("s3cr3t", rq)
    """

    # OFX header/signon defaults
    userid: str = AUTH_PLACEHOLDER
    clientuid: str | None = None
    org: str | None = None
    fid: str | None = None
    version: int = 203
    appid: str = "QWIN"
    appver: str = "2700"
    language: str = "ENG"
    useragent: str = "InetClntApp/3.0"

    # Formatting defaults
    prettyprint: bool = False
    close_elements: bool = True
    # The header's ENCODING (OFXv1) or XML declaration's encoding (OFXv2), and
    # OFXv1's CHARSET; None for the header's default
    encoding: str | None = None
    charset: str | None = None

    # Stmt request
    bankid: str | None = None
    brokerid: str | None = None
    persist_cookies: bool = True

    @override
    def __repr__(self) -> str:
        r = (
            "{cls}(url={url!r}, userid={userid!r}, clientuid={clientuid!r}, "
            "org={org!r}, fid={fid!r}, version={version}, appid={appid!r}, "
            "appver={appver!r}, language={language!r}, prettyprint={prettyprint}, "
            "close_elements={close_elements}, encoding={encoding!r}, "
            "charset={charset!r}, bankid={bankid!r}, brokerid={brokerid!r})"
        )
        attrs = dict(vars(self.__class__))
        attrs.update(vars(self))
        attrs["cls"] = self.__class__.__name__
        return r.format(**attrs)

    def __init__(
        self,
        url: str,
        userid: str | None = None,
        clientuid: str | None = None,
        org: str | None = None,
        fid: str | None = None,
        version: int | None = None,
        appid: str | None = None,
        appver: str | None = None,
        language: str | None = None,
        prettyprint: bool | None = None,
        close_elements: bool | None = None,
        bankid: str | None = None,
        brokerid: str | None = None,
        useragent: str | None = None,
        persist_cookies: bool | None = None,
        *,
        encoding: str | None = None,
        charset: str | None = None,
    ):
        self.url: str = url

        for attr in [
            "userid",
            "clientuid",
            "org",
            "fid",
            "version",
            "appid",
            "appver",
            "language",
            "prettyprint",
            "close_elements",
            "encoding",
            "charset",
            "bankid",
            "brokerid",
            "useragent",
            "persist_cookies",
        ]:
            value = locals()[attr]
            if value is not None:
                setattr(self, attr, value)

        if (not self.close_elements) and self.version >= 200:
            raise ValueError(f"OFX version {self.version} must close all tags")

        # Allow persistent cookies in case PROFRS sets cookies that are needed by
        # subsequent STMTRQ or what have you.
        self.cookiejar: http.cookiejar.CookieJar = http.cookiejar.CookieJar()

    @classmethod
    def uuid(cls) -> str:
        """Return a new UUID each time called. Wrapper we can mock for testing."""
        return str(uuid.uuid4()).upper()

    @property
    def http_headers(self) -> dict[str, str]:
        """Pass to urllib.request.urlopen()"""
        mimetype = "application/x-ofx"
        # Python libraries such as ``urllib.request`` and ``requests``
        # identify themselves in the ``User-Agent`` header,
        # which apparently displeases some FIs
        return {
            "User-Agent": self.useragent,
            "Content-Type": mimetype,
            # Apparently Amex is unhappy unless it sees a MIME type of application/xml
            # with some quality rating - ANY quality rating, it seems.
            "Accept": f"*/*, {mimetype}, application/xml;q=0.9",
        }

    def dtclient(self) -> datetime.datetime:
        """
        Wrapper we can mock for testing.
        (as opposed to datetime.datetime, which is a C extension)
        """
        return datetime.datetime.now(UTC)

    def _url_from_profile(
        self,
        dryrun: bool,
        skip_profile: bool,
        timeout: float | None,
        gen_newfileuid: bool,
    ) -> str:
        if dryrun:
            return ""
        if skip_profile:
            return self.url
        RqCls2url = self._get_service_urls(
            timeout=timeout, gen_newfileuid=gen_newfileuid
        )
        urls = set(RqCls2url.values())
        if len(urls) != 1:
            raise ValueError(f"Expected 1 service URL, got {len(urls)}: {urls}")
        return str(urls.pop())

    def request_statements(
        self,
        password: str,
        *requests: RequestParam,
        gen_newfileuid: bool = True,
        dryrun: bool = False,
        timeout: float | None = None,
        skip_profile: bool = False,
    ) -> BinaryIO:
        """
        Package and send OFX statement requests
        (STMTRQ/CCSTMTRQ/INVSTMTRQ/STMTENDRQ/CCSTMTENDRQ).
        """
        url = self._url_from_profile(dryrun, skip_profile, timeout, gen_newfileuid)
        if url:
            logger.info(f"Service url={url}")

        logger.info(f"Creating statement requests for {requests}")
        # Group requests by type, and wrap each group in *TRNRQs, which
        # wrap_stmtrq() pairs with the *MSGSRQV1 class that contains them.
        # Groups go in order of class name, as do the messages.
        by_type: dict[type[RequestParam], list[RequestParam]] = {}
        for rq in sorted(requests, key=lambda rq: type(rq).__name__):
            by_type.setdefault(type(rq), []).append(rq)
        wrapped = [wrap_stmtrq(rqs[0], rqs, self) for rqs in by_type.values()]
        wrapped.sort(key=lambda pair: pair[0].__name__)

        by_msg: dict[type[Message], list[TrnRequest]] = {}
        for msgcls, trnrqs in wrapped:
            by_msg.setdefault(msgcls, []).extend(trnrqs)
        # Keyed by the name of the OFX element for each message class.
        # wrap_stmtrq() pairs each message class with requests it can hold,
        # which type checkers can't follow.
        msgs: dict[str, Any] = {
            msgcls.__name__.lower(): msgcls(*cast("list[Any]", trnrqs))
            for msgcls, trnrqs in by_msg.items()
        }
        logger.debug(f"Wrapped statement request messages: {msgs}")

        signon = self.signon(password)
        ofx = OFX(signonmsgsrqv1=signon, **msgs)

        newfileuid = self.uuid() if gen_newfileuid else None

        return self.download(
            ofx,
            newfileuid=newfileuid,
            dryrun=dryrun,
            timeout=timeout,
            url=url,
        )

    def _get_service_urls(
        self,
        timeout: float | None = None,
        gen_newfileuid: bool = True,
    ) -> dict[type[RequestParam], str]:
        """Query OFX profile endpoint to construct mapping of statement request
        data container to URL providing that service.
        """
        profile = self.request_profile(
            gen_newfileuid=gen_newfileuid,
            timeout=timeout,
        )
        profrs = _parse_proftrnrs(profile).profrs
        if profrs is None:
            raise ValueError("Profile response missing PROFRS")

        urls: dict[type[RequestParam], str] = {}
        for msgset in profrs.msgsetlist:
            if isinstance(msgset, BANKMSGSET):
                bank = msgset.bankmsgsetv1
                urls[StmtRq] = bank.msgsetcore.url
                if bank.closingavail:
                    urls[StmtEndRq] = bank.msgsetcore.url
            elif isinstance(msgset, CREDITCARDMSGSET):
                cc = msgset.creditcardmsgsetv1
                urls[CcStmtRq] = cc.msgsetcore.url
                if cc.closingavail:
                    urls[CcStmtEndRq] = cc.msgsetcore.url
            elif isinstance(msgset, INVSTMTMSGSET):
                urls[InvStmtRq] = msgset.invstmtmsgsetv1.msgsetcore.url

        return urls

    def request_profile(
        self,
        version: int | None = None,
        gen_newfileuid: bool = True,
        prettyprint: bool | None = None,
        close_elements: bool | None = None,
        dryrun: bool = False,
        timeout: float | None = None,
        url: str | None = None,
        persist: bool = True,
    ) -> BinaryIO:
        """Request/cache OFX profiles (PROFRS).

        ofxget.scan_profile() overrides version/prettyprint/close_elements.
        Pass ``persist=False`` to leave the on-disk profile cache unchanged.
        """
        filename = f"{self.org}-{self.fid}.profrs"
        persistdir = DATADIR / "fiprofiles"
        persistpath = persistdir / filename

        profrs: BytesIO | None
        if persistpath.exists():
            with open(persistpath, "rb") as f:
                profrs = BytesIO(f.read())

            cached = _parse_proftrnrs(profrs).profrs
            if cached is None:
                raise ValueError(f"Cached profile {persistpath} missing PROFRS")
            dtprofup = cached.dtprofup
        else:
            persistdir.mkdir(parents=True, exist_ok=True)
            profrs = None
            dtprofup = None

        response = self._request_profile(
            dtprofup=dtprofup,
            version=version,
            gen_newfileuid=gen_newfileuid,
            prettyprint=prettyprint,
            close_elements=close_elements,
            dryrun=dryrun,
            timeout=timeout,
            url=url,
        )

        if dryrun:
            return response

        proftrnrs = _parse_proftrnrs(response)

        #  If the client has the latest version of the FIs profile, the server returns
        #  status code 1 in the <STATUS> aggregate of the profile-transaction aggregate
        #  <PROFTRNRS>. The server does not return a profile- response aggregate <PROFRS>.

        #  If the client does not have the latest version of the FI profile, the server
        #  responds with the profile-response aggregate <PROFRS> in the profile-transaction
        #  aggregate <PROFTRNRS>.
        if proftrnrs.status.code == 1:
            if profrs is None:
                raise ValueError("Profile response required but not provided")
            response = profrs
        else:
            if proftrnrs.status.code != 0:
                raise ValueError(
                    f"Profile response status code {proftrnrs.status.code}"
                )
            if proftrnrs.profrs is None:
                raise ValueError("Profile response missing PROFRS")
            dtprofup_server = proftrnrs.profrs.dtprofup
            if dtprofup is not None and dtprofup > dtprofup_server:
                raise ValueError(
                    f"Profile update date {dtprofup} is newer than server's {dtprofup_server}"
                )

            # Cache the updated PROFRS sent by the server
            if persist:
                response.seek(0)
                with open(persistpath, "wb") as f:
                    f.write(response.read())

        # Rewind PROFRS so it can be returned cleanly after having been parsed.
        response.seek(0)

        return response

    def _request_profile(
        self,
        dtprofup: datetime.datetime | None = None,
        version: int | None = None,
        gen_newfileuid: bool = True,
        prettyprint: bool | None = None,
        close_elements: bool | None = None,
        dryrun: bool = False,
        timeout: float | None = None,
        url: str | None = None,
    ) -> BytesIO:
        """Package and send OFX profile requests (PROFRQ)."""
        logger.info("Creating profile request")

        if dtprofup is None:
            dtprofup = datetime.datetime(1990, 1, 1, tzinfo=UTC)
        profrq = PROFRQ(clientrouting="NONE", dtprofup=dtprofup)
        proftrnrq = PROFTRNRQ(trnuid=self.uuid(), profrq=profrq)

        logger.debug(f"Wrapped profile request: {proftrnrq}")

        user = password = AUTH_PLACEHOLDER
        signon = self.signon(password, userid=user)

        ofx = OFX(signonmsgsrqv1=signon, profmsgsrqv1=PROFMSGSRQV1(proftrnrq))

        newfileuid = self.uuid() if gen_newfileuid else None

        return self.download(
            ofx,
            version=version,
            newfileuid=newfileuid,
            prettyprint=prettyprint,
            close_elements=close_elements,
            dryrun=dryrun,
            timeout=timeout,
            url=url,
        )

    def request_accounts(
        self,
        password: str,
        dtacctup: datetime.datetime,
        dryrun: bool = False,
        version: int | None = None,
        gen_newfileuid: bool = True,
        timeout: float | None = None,
        skip_profile: bool = False,
    ) -> BinaryIO:
        """
        Package and send OFX account info requests (ACCTINFORQ)
        """
        url = self._url_from_profile(dryrun, skip_profile, timeout, gen_newfileuid)
        logger.info("Creating account info request")
        signon = self.signon(password)

        acctinforq = ACCTINFORQ(dtacctup=dtacctup)
        acctinfotrnrq = ACCTINFOTRNRQ(trnuid=self.uuid(), acctinforq=acctinforq)
        msgs = SIGNUPMSGSRQV1(acctinfotrnrq)

        logger.debug(f"Wrapped account info request messages: {msgs}")

        ofx = OFX(signonmsgsrqv1=signon, signupmsgsrqv1=msgs)

        newfileuid = self.uuid() if gen_newfileuid else None

        return self.download(
            ofx,
            version=version,
            newfileuid=newfileuid,
            dryrun=dryrun,
            timeout=timeout,
            url=url,
        )

    def request_tax1099(
        self,
        password: str,
        *taxyears: int | str,
        acctnum: str | None = None,
        recid: str | None = None,
        include_pdf: bool = False,
        gen_newfileuid: bool = True,
        dryrun: bool = False,
        timeout: float | None = None,
        skip_profile: bool = False,
    ) -> BinaryIO:
        """
        Request US federal income tax form 1099 (TAX1099RQ)

        ``include_pdf`` asks the server to send a PDF of each form too.
        """
        url = self._url_from_profile(dryrun, skip_profile, timeout, gen_newfileuid)
        logger.info("Creating tax 1099 request")
        signon = self.signon(password)

        rq = TAX1099RQ(
            *(int(year) for year in taxyears),
            acctnum=acctnum or None,
            recid=recid or None,
            includepdfattachments=True if include_pdf else None,
        )
        msgs = TAX1099MSGSRQV1(TAX1099TRNRQ(trnuid=self.uuid(), tax1099rq=rq))

        logger.debug(f"Wrapped tax 1099 request messages: {msgs}")

        ofx = OFX(signonmsgsrqv1=signon, tax1099msgsrqv1=msgs)

        newfileuid = self.uuid() if gen_newfileuid else None

        return self.download(
            ofx,
            newfileuid=newfileuid,
            dryrun=dryrun,
            timeout=timeout,
            url=url,
        )

    def signon(
        self,
        userpass: str,
        userid: str | None = None,
        sesscookie: str | None = None,
    ) -> SIGNONMSGSRQV1:
        """Construct SONRQ; package in SIGNONMSGSRQV1"""
        if self.org:
            fi: FI | None = FI(org=self.org, fid=self.fid)
        else:
            fi = None

        if userid is None:
            userid = self.userid

        # CLIENTUID was introduced to the spec in OFXv1.0.3
        if self.version < 103:
            clientuid = None
        else:
            clientuid = self.clientuid

        sonrq = SONRQ(
            dtclient=self.dtclient(),
            userid=userid,
            userpass=userpass,
            language=self.language,
            fi=fi,
            sesscookie=sesscookie,
            appid=self.appid,
            appver=self.appver,
            clientuid=clientuid,
        )
        return SIGNONMSGSRQV1(sonrq=sonrq)

    def stmttrnrq(
        self,
        bankid: str,
        acctid: str,
        accttype: AcctType,
        dtstart: datetime.datetime | None = None,
        dtend: datetime.datetime | None = None,
        inctran: bool = True,
    ) -> STMTTRNRQ:
        """Construct STMTRQ; package in STMTTRNRQ"""
        acct = BANKACCTFROM(bankid=bankid, acctid=acctid, accttype=accttype)
        inctran_ = INCTRAN(dtstart=dtstart, dtend=dtend, include=inctran)
        stmtrq = STMTRQ(bankacctfrom=acct, inctran=inctran_)
        trnuid = self.uuid()
        return STMTTRNRQ(trnuid=trnuid, stmtrq=stmtrq)

    def stmtendtrnrq(
        self,
        bankid: str,
        acctid: str,
        accttype: AcctType,
        dtstart: datetime.datetime | None = None,
        dtend: datetime.datetime | None = None,
    ) -> STMTENDTRNRQ:
        """Construct STMTENDRQ; package in STMTENDTRNRQ"""
        acct = BANKACCTFROM(bankid=bankid, acctid=acctid, accttype=accttype)
        stmtrq = STMTENDRQ(bankacctfrom=acct, dtstart=dtstart, dtend=dtend)
        trnuid = self.uuid()
        return STMTENDTRNRQ(trnuid=trnuid, stmtendrq=stmtrq)

    def ccstmttrnrq(
        self,
        acctid: str,
        dtstart: datetime.datetime | None = None,
        dtend: datetime.datetime | None = None,
        inctran: bool = True,
    ) -> CCSTMTTRNRQ:
        """Construct CCSTMTRQ; package in CCSTMTTRNRQ"""
        acct = CCACCTFROM(acctid=acctid)
        inctran_ = INCTRAN(dtstart=dtstart, dtend=dtend, include=inctran)
        stmtrq = CCSTMTRQ(ccacctfrom=acct, inctran=inctran_)
        trnuid = self.uuid()
        return CCSTMTTRNRQ(trnuid=trnuid, ccstmtrq=stmtrq)

    def ccstmtendtrnrq(
        self,
        acctid: str,
        dtstart: datetime.datetime | None = None,
        dtend: datetime.datetime | None = None,
    ) -> CCSTMTENDTRNRQ:
        """Construct CCSTMTENDRQ; package in CCSTMTENDTRNRQ"""
        acct = CCACCTFROM(acctid=acctid)
        stmtrq = CCSTMTENDRQ(ccacctfrom=acct, dtstart=dtstart, dtend=dtend)
        trnuid = self.uuid()
        return CCSTMTENDTRNRQ(trnuid=trnuid, ccstmtendrq=stmtrq)

    def invstmttrnrq(
        self,
        acctid: str,
        brokerid: str,
        dtstart: datetime.datetime | None = None,
        dtend: datetime.datetime | None = None,
        inctran: bool = True,
        incoo: bool = False,
        dtasof: datetime.datetime | None = None,
        incpos: bool = True,
        incbal: bool = True,
    ) -> INVSTMTTRNRQ:
        """Construct INVSTMTRQ; package in INVSTMTTRNRQ"""
        acct = INVACCTFROM(acctid=acctid, brokerid=brokerid)
        if inctran:
            inctran_: INCTRAN | None = INCTRAN(
                dtstart=dtstart, dtend=dtend, include=inctran
            )
        else:
            inctran_ = None
        incpos_ = INCPOS(dtasof=dtasof, include=incpos)
        stmtrq = INVSTMTRQ(
            invacctfrom=acct,
            inctran=inctran_,
            incoo=incoo,
            incpos=incpos_,
            incbal=incbal,
        )
        trnuid = self.uuid()
        return INVSTMTTRNRQ(trnuid=trnuid, invstmtrq=stmtrq)

    def download(
        self,
        ofx: OFX,
        version: int | None = None,
        oldfileuid: str | None = None,
        newfileuid: str | None = None,
        prettyprint: bool | None = None,
        close_elements: bool | None = None,
        dryrun: bool = False,
        timeout: float | None = None,
        url: str | None = None,
    ) -> BytesIO:
        """
        Package complete OFX tree and POST to server.

        N.B. ``version`` / ``prettyprint`` / ``close_elements`` kwargs are
        basically hacks for ``scripts.ofxget.scan_profile()``; ordinarily you
        should initialize the ``OFXClient`` with the proper version# and
        formatting parameters, rather than overriding the client config here.

        Optional kwargs:
            ``version`` - OFX version to report in header
            ``oldfileuid`` - OLDFILEUID to report in header
            ``newfileuid`` - NEWFILEUID to report in header
            ``prettyprint`` - add newlines between tags and indentation
            ``close_elements`` - add markup closing tags to leaf elements
            ``dryrun`` - dump serialized request to stdout instead of POSTing
            ``timeout`` - HTTP connection timeout (in seconds)
        """
        request = self.serialize(
            ofx,
            version=version,
            oldfileuid=oldfileuid,
            newfileuid=newfileuid,
            prettyprint=prettyprint,
            close_elements=close_elements,
        )
        # The body is in the encoding its header declares; for the log, what
        # isn't UTF-8 is replaced.  Secret elements' tags are ASCII, so they're
        # still hidden.
        logger.debug(f"Finished request: {_redact(request.decode('utf_8', 'replace'))}")

        if dryrun:
            return BytesIO(request)

        if url is None:
            url = self.url

        # NB: we resolve the url opener here instead of in __init__ because the tests
        #     mock urlopen after instantiating the OFXClient object
        response = self.post_request(url, request, timeout)
        return BytesIO(response)

    def post_request(
        self, url: str, serialized_request: bytes, timeout: float | None
    ) -> bytes:
        """Separated out to facilitate mocking in unit tests."""
        if timeout in (None, False):
            timeout = 10.0

        if USE_REQUESTS:
            logger.info("Using requests lib to post request")
            with requests.Session() as sess:
                if self.persist_cookies:
                    # Share our jar, so cookies the server sets persist between
                    # requests; requests accepts any CookieJar, though its stubs
                    # declare its RequestsCookieJar subclass
                    sess.cookies = self.cookiejar  # type: ignore[assignment]  # pyright: ignore[reportAttributeAccessIssue]

                # Replace session default headers entirely rather than merging
                # via the headers= kwarg. Some FIs (e.g. Amex) validate HTTP
                # header ordering and reject requests where User-Agent is not
                # the first header — which happens when requests prepends its
                # own defaults before ours.
                sess.headers.clear()
                sess.headers.update(self.http_headers)

                response = sess.request(
                    method="POST",
                    url=url,
                    data=serialized_request,
                    timeout=timeout,
                )
            # Raise for an HTTP error status, as urllib does
            response.raise_for_status()
            return response.content

        else:
            logger.info("Using urllib to post request")
            handlers: list[urllib_request.BaseHandler] = []
            if self.persist_cookies:
                handlers.append(urllib_request.HTTPCookieProcessor(self.cookiejar))
            opener = urllib_request.build_opener(*handlers)

            req = urllib_request.Request(
                url, method="POST", data=serialized_request, headers=self.http_headers
            )

            response = opener.open(req, timeout=timeout)
            return bytes(response.read())

    def serialize(
        self,
        ofx: OFX,
        version: int | None = None,
        oldfileuid: str | None = None,
        newfileuid: str | None = None,
        prettyprint: bool | None = None,
        close_elements: bool | None = None,
    ) -> bytes:
        """
        Transform a ``models.OFX`` instance into bytestring representation
        with OFX header prepended.

        N.B. ``version`` / ``prettyprint`` / ``close_elements`` kwargs are
        basically hacks for ``scripts.ofxget.scan_profile()``; ordinarily you
        should initialize the ``OFXClient`` with the proper version# and
        formatting parameters, rather than overriding the client config here.

        Optional kwargs:
            ``version`` - OFX version to report in header
            ``oldfileuid`` - OLDFILEUID to report in header
            ``newfileuid`` - NEWFILEUID to report in header
            ``prettyprint`` - add newlines between tags and indentation
            ``close_elements`` - add markup closing tags to leaf elements
        """
        if version is None:
            version = self.version
        if prettyprint is None:
            prettyprint = self.prettyprint
        if close_elements is None:
            close_elements = self.close_elements

        header = make_header(
            version=version,
            oldfileuid=oldfileuid,
            newfileuid=newfileuid,
            encoding=self.encoding,
            # OFXv2 has no CHARSET; ofxget scan_profile() tries both versions
            charset=self.charset if version < 200 else None,
        )
        return serialize(
            ofx, header, prettyprint=prettyprint, close_elements=close_elements
        )


def _parse_proftrnrs(source: BinaryIO) -> PROFTRNRS:
    """Parse a profile response and return its PROFTRNRS."""
    parser = OFXTree()
    parser.parse(source)
    ofx: OFX = parser.convert()
    msgs = ofx.profmsgsrsv1
    if msgs is None or len(msgs) == 0:
        raise ValueError("Profile response missing PROFMSGSRSV1")
    return msgs[0]


_R = TypeVar("_R", bound=RequestParam)


def _all_of(cls: type[_R], rqs: Iterable[RequestParam]) -> list[_R]:
    """The requests in ``rqs``, which must all be instances of ``cls``"""
    rqs_ = list(rqs)
    for rq in rqs_:
        if not isinstance(rq, cls):
            raise TypeError(f"Can't group {type(rq).__name__} with {cls.__name__}")
    return cast(list[_R], rqs_)


def wrap_stmtrq(
    nt: RequestParam, rqs: Iterable[RequestParam], client: OFXClient
) -> tuple[type[Message], list[TrnRequest]]:
    """
    Wrap ``rqs``, requests of the same type as ``nt``, in *TRNRQs, paired with
    the *MSGSRQV1 class that contains them.
    """
    trnrqs: list[TrnRequest]
    match nt:
        case StmtRq():
            trnrqs = [
                client.stmttrnrq(
                    bankid=cast(str, client.bankid),
                    acctid=rq.acctid,
                    accttype=rq.accttype,
                    dtstart=rq.dtstart,
                    dtend=rq.dtend,
                    inctran=rq.inctran,
                )
                for rq in _all_of(StmtRq, rqs)
            ]
            return BANKMSGSRQV1, trnrqs
        case CcStmtRq():
            trnrqs = [
                client.ccstmttrnrq(
                    acctid=rq.acctid,
                    dtstart=rq.dtstart,
                    dtend=rq.dtend,
                    inctran=rq.inctran,
                )
                for rq in _all_of(CcStmtRq, rqs)
            ]
            return CREDITCARDMSGSRQV1, trnrqs
        case InvStmtRq():
            trnrqs = [
                client.invstmttrnrq(
                    acctid=rq.acctid,
                    brokerid=cast(str, client.brokerid),
                    dtstart=rq.dtstart,
                    dtend=rq.dtend,
                    dtasof=rq.dtasof,
                    inctran=rq.inctran,
                    incoo=rq.incoo,
                    incpos=rq.incpos,
                    incbal=rq.incbal,
                )
                for rq in _all_of(InvStmtRq, rqs)
            ]
            return INVSTMTMSGSRQV1, trnrqs
        case StmtEndRq():
            trnrqs = [
                client.stmtendtrnrq(
                    bankid=cast(str, client.bankid),
                    acctid=rq.acctid,
                    accttype=rq.accttype,
                    dtstart=rq.dtstart,
                    dtend=rq.dtend,
                )
                for rq in _all_of(StmtEndRq, rqs)
            ]
            return BANKMSGSRQV1, trnrqs
        case CcStmtEndRq():
            trnrqs = [
                client.ccstmtendtrnrq(
                    acctid=rq.acctid, dtstart=rq.dtstart, dtend=rq.dtend
                )
                for rq in _all_of(CcStmtEndRq, rqs)
            ]
            return CREDITCARDMSGSRQV1, trnrqs
        case _:  # pyright: ignore[reportUnnecessaryComparison]
            # Reachable only from untyped callers
            msg = f"Not a *StmtRq/*StmtEndRq: {nt.__class__.__name__}"  # pyright: ignore[reportUnreachable]
            raise ValueError(msg)
