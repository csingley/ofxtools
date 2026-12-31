"""
Client signon - OFX Section 2.5
"""

from __future__ import annotations

__all__ = [
    "FI",
    "MFACHALLENGE",
    "MFACHALLENGEA",
    "SONRQ",
    "SONRS",
    "PINCHRQ",
    "PINCHRS",
    "PINCHTRNRQ",
    "PINCHTRNRS",
    "CHALLENGERQ",
    "CHALLENGERS",
    "CHALLENGETRNRQ",
    "CHALLENGETRNRS",
    "MFACHALLENGERQ",
    "MFACHALLENGERS",
    "MFACHALLENGETRNRQ",
    "MFACHALLENGETRNRS",
    "SIGNONMSGSRQV1",
    "SIGNONMSGSRSV1",
    "SIGNONMSGSETV1",
    "SIGNONMSGSET",
]


# stdlib imports
import datetime
import xml.etree.ElementTree as ET
from copy import deepcopy
from typing import Annotated, ClassVar, final

# local imports
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.common import MSGSETCORE, STATUS
from ofxtools.models.i18n import LangCode
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import (
    Length,
    ListAggregate,
    Unsupported,
)
from ofxtools.utils import override

MFAPHRASEIDS = {
    "MFA1": "City of birth",
    "MFA2": "Date of birth, formatted MM/DD/YYYY",
    "MFA3": "Debit card number",
    "MFA4": "Father’s middle name",
    "MFA5": "Favorite color",
    "MFA6": "First pet’s name",
    "MFA7": "Five digit ZIP code",
    "MFA8": "Grandmother’s maiden name on your father’s side",
    "MFA9": "Grandmother’s maiden name on your mother’s side",
    "MFA10": "Last four digits of your cell phone number",
    "MFA11": "Last four digits of your daytime phone number",
    "MFA12": "Last four digits of your home phone number",
    "MFA13": "Last four digits of your social sescurity number",
    "MFA14": "Last four digits of your tax ID",
    "MFA15": "Month of birth of youngest sibling, do not abbreviate",
    "MFA16": "Mother’s maiden name",
    "MFA17": "Mother’s middle name",
    "MFA18": "Name of the company where you had your first job",
    "MFA19": "Name of the manufacturer of your first car",
    "MFA20": "Name of the street you grew up on",
    "MFA21": "Name of your high school football team, do not include high school name, e.g. 'Beavers' rather than 'Central High Beavers'",
    "MFA22": "Recent deposit or recent withdrawal amount",
    "MFA23": "Year of birth, formatted YYYY",
    "MFA24": "",
    "MFA25": "",
    "MFA26": "",
    "MFA27": "",
    "MFA28": "",
    "MFA29": "",
    "MFA30": "",
    "MFA101": "Datetime, formatted YYYYMMDDHHMMSS",
    "MFA102": "Host name",
    "MFA103": "IP Address",
    "MFA104": "MAC Address",
    "MFA105": "Operating System version",
    "MFA106": "Processor architecture, e.g. I386",
    "MFA107": " UserAgent",
    "MFA108": "",
    "MFA109": "",
    "MFA110": "",
}


@final
@typed_init
class FI(Aggregate):
    """OFX section 2.5.1.8"""

    org: Annotated[str, Length(32)]
    fid: Annotated[str | None, Length(32)] = None


@final
@typed_init
class MFACHALLENGE(Aggregate):
    """OFX Section 2.5.4.2"""

    mfaphraseid: Annotated[str, Length(32)]
    mfaphraselabel: Annotated[str | None, Length(64)] = None


@final
@typed_init
class MFACHALLENGEA(Aggregate):
    """OFX Section 2.5.4.5"""

    mfaphraseid: Annotated[str, Length(32)]
    mfaphrasea: Annotated[str, Length(64)]


@final
class SONRQ(Aggregate[MFACHALLENGEA]):
    """OFX section 2.5.1.2"""

    dtclient: datetime.datetime
    userid: Annotated[str | None, Length(32)] = None
    userpass: Annotated[str | None, Length(171)] = None
    userkey: Annotated[str | None, Length(64)] = None
    accesstoken: Annotated[str | None, Length(1000)] = None
    genuserkey: bool | None = None
    language: LangCode
    fi: FI | None = None
    sesscookie: Annotated[str | None, Length(1000)] = None
    appid: Annotated[str, Length(5)]
    appver: Annotated[str, Length(4)]
    appkey: Annotated[str | None, Length(10000)] = None
    clientuid: Annotated[str | None, Length(36)] = None
    usercred1: Annotated[str | None, Length(171)] = None
    usercred2: Annotated[str | None, Length(171)] = None
    authtoken: Annotated[str | None, Length(171)] = None
    accesskey: Annotated[str | None, Length(1000)] = None
    mfachallengea: ClassVar = ListAggregate(MFACHALLENGEA)
    ofxextension: ClassVar = Unsupported()

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        #  "Either <USERID> and <USERPASS> or <USERKEY>, but not both"
        userid = kwargs.get("userid", None)
        userpass = kwargs.get("userpass", None)
        userkey = kwargs.get("userkey", None)
        if not ((userid and userpass) or userkey) or ((userid or userpass) and userkey):
            raise ValueError(
                f"{cls.__name__} must contain either <USERID> and <USERPASS> "
                + "or <USERKEY>, but not both"
            )

        super().validate_args(*args, **kwargs)


@final
@typed_init
class SONRS(Aggregate):
    """OFX section 2.5.1.3"""

    status: STATUS
    dtserver: datetime.datetime
    userkey: Annotated[str | None, Length(64)] = None
    tskeyexpire: datetime.datetime | None = None
    language: LangCode
    dtprofup: datetime.datetime | None = None
    dtacctup: datetime.datetime | None = None
    fi: FI | None = None
    sesscookie: Annotated[str | None, Length(1000)] = None
    accesskey: Annotated[str | None, Length(1000)] = None
    ofxextension: ClassVar = Unsupported()
    # Intuit's extensions, for Quicken and QuickBooks (Web Connect): <INTU.BID>,
    # the institution's ID that Intuit assigns, and <INTU.USERID>, the user ID
    # for the data.  They follow the spec's elements.
    intu_bid: str | None = None
    intu_userid: Annotated[str | None, Length(32)] = None

    # Intuit's tags, whose "." a Python name can't have
    _INTU: ClassVar[dict[str, str]] = {
        "INTU.BID": "INTU_BID",
        "INTU.USERID": "INTU_USERID",
    }

    @staticmethod
    @override
    def groom(elem: ET.Element) -> ET.Element:
        """
        Rename Intuit's tags, such as INTU.BID to INTU_BID, and move them to the
        end, where the models put them: OFX doesn't say where an extension's
        tags go, and they were read anywhere when they were skipped.
        """
        # Keep input free of side effects
        elem = deepcopy(elem)
        intu = [child for child in elem if child.tag in SONRS._INTU]
        for child in intu:
            elem.remove(child)
        order = list(SONRS._INTU)
        for child in sorted(intu, key=lambda child: order.index(child.tag)):
            child.tag = SONRS._INTU[child.tag]
            elem.append(child)
        # Drops other extensions' tags, such as INTU.BANKID
        return Aggregate.groom(elem)

    @staticmethod
    @override
    def ungroom(elem: ET.Element) -> ET.Element:
        """Rename INTU_BID back to INTU.BID, and so on"""
        # Keep input free of side effects
        elem = deepcopy(elem)
        tags = {name: tag for tag, name in SONRS._INTU.items()}
        for child in elem:
            if child.tag in tags:
                child.tag = tags[child.tag]
        return Aggregate.ungroom(elem)

    # Human-friendly attribute aliases
    @property
    def org(self) -> str:
        if self.fi is None:
            raise AttributeError("'SONRS' object has no attribute 'org'")
        return self.fi.org

    @property
    def fid(self) -> str | None:
        if self.fi is None:
            raise AttributeError("'SONRS' object has no attribute 'fid'")
        return self.fi.fid


@final
@typed_init
class PINCHRQ(Aggregate):
    """OFX Section 2.5.2.1"""

    userid: Annotated[str, Length(32)]
    newuserpass: Annotated[str, Length(32)]


@final
@typed_init
class PINCHRS(Aggregate):
    """OFX Section 2.5.2.2"""

    userid: Annotated[str, Length(32)]
    dtchanged: datetime.datetime | None = None


@final
@typed_init
class PINCHTRNRQ(TrnRq):
    """OFX Section 2.5.2.1"""

    pinchrq: PINCHRQ


@final
@typed_init
class PINCHTRNRS(TrnRs):
    """OFX Section 2.5.2.2"""

    pinchrs: PINCHRS


@final
@typed_init
class CHALLENGERQ(Aggregate):
    """OFX Section 2.5.3.1"""

    userid: Annotated[str, Length(32)]
    ficertid: Annotated[str | None, Length(64)] = None


@final
@typed_init
class CHALLENGERS(Aggregate):
    """OFX Section 2.5.3.2"""

    userid: Annotated[str, Length(32)]
    nonce: Annotated[str, Length(16)]
    ficertid: Annotated[str, Length(64)]


@final
@typed_init
class CHALLENGETRNRQ(TrnRq):
    """OFX Section 2.5.3.1"""

    challengerq: CHALLENGERQ


@final
@typed_init
class CHALLENGETRNRS(TrnRs):
    """OFX Section 2.5.3.2"""

    challengers: CHALLENGERS


@final
@typed_init
class MFACHALLENGERQ(Aggregate):
    """OFX Section 2.5.4.1"""

    dtclient: datetime.datetime


@final
class MFACHALLENGERS(Aggregate[MFACHALLENGE]):
    """OFX Section 2.5.4.2"""

    mfachallenge: ClassVar = ListAggregate(MFACHALLENGE)

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # "Challenge question aggregate (1 or more)"
        if len(args) == 0:
            raise ValueError(f"{cls.__name__} must contain at least one item")

        super().validate_args(*args, **kwargs)


@final
@typed_init
class MFACHALLENGETRNRQ(TrnRq):
    """OFX Section 2.5.4.1"""

    mfachallengerq: MFACHALLENGERQ


@final
@typed_init
class MFACHALLENGETRNRS(TrnRs):
    """OFX Section 2.5.4.2"""

    mfachallengers: MFACHALLENGERS


@final
@typed_init
class SIGNONMSGSRQV1(Aggregate):
    """OFX Section 2.5"""

    sonrq: SONRQ
    pinchtrnrq: PINCHTRNRQ | None = None
    challengetrnrq: CHALLENGETRNRQ | None = None
    mfachallengetrnrq: MFACHALLENGETRNRQ | None = None


@final
@typed_init
class SIGNONMSGSRSV1(Aggregate):
    """OFX Section 2.5"""

    sonrs: SONRS
    pinchtrnrs: PINCHTRNRS | None = None
    challengetrnrs: CHALLENGETRNRS | None = None
    mfachallengetrnrs: MFACHALLENGETRNRS | None = None


@final
@typed_init
class SIGNONMSGSETV1(Aggregate):
    """OFX section 2.5.5"""

    msgsetcore: MSGSETCORE


@final
@typed_init
class SIGNONMSGSET(Aggregate):
    """OFX section 2.5.5"""

    signonmsgsetv1: SIGNONMSGSETV1
