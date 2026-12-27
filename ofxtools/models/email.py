"""
email - OFX Section 9
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "MAIL",
    "MAILRQ",
    "MAILRS",
    "MAILTRNRQ",
    "MAILTRNRS",
    "MAILSYNCRQ",
    "MAILSYNCRS",
    "GETMIMERQ",
    "GETMIMERS",
    "GETMIMETRNRQ",
    "GETMIMETRNRS",
    "EMAILMSGSRQV1",
    "EMAILMSGSRSV1",
    "EMAILMSGSETV1",
    "EMAILMSGSET",
]


# stdlib imports
import datetime
import logging
import xml.etree.ElementTree as ET
from copy import deepcopy
from typing import Annotated, ClassVar, final

from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.common import MSGSETCORE
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList, TrnRq, TrnRs

# local imports
from ofxtools.Types import Length, ListAggregate
from ofxtools.utils import override

logger = logging.getLogger(__name__)


@final
@typed_init
class MAIL(Aggregate):
    """OFX section 9.2.2"""

    userid: Annotated[str, Length(32)]
    dtcreated: datetime.datetime
    frm: Annotated[str, Length(32)]
    to: Annotated[str, Length(32)]
    subject: Annotated[str, Length(60)]
    msgbody: Annotated[str, Length(10000)]
    incimages: bool
    usehtml: bool

    @staticmethod
    @override
    def groom(elem: ET.Element) -> ET.Element:
        """
        Rename all Elements tagged FROM (reserved Python keyword) to FROM
        """
        # Keep input free of side effects
        elem = deepcopy(elem)

        frm = elem.find("./FROM")
        if frm is not None:
            logger.debug("Renaming <FROM> to <FRM>")
            frm.tag = "FRM"

        return Aggregate.groom(elem)

    @staticmethod
    @override
    def ungroom(elem: ET.Element) -> ET.Element:
        """
        Rename FRM back to FROM
        """
        # Keep input free of side effects
        elem = deepcopy(elem)

        frm = elem.find("./FRM")
        if frm is not None:
            logger.debug("Renaming <FRM> to <FROM>")
            frm.tag = "FROM"

        return Aggregate.ungroom(elem)


@final
@typed_init
class MAILRQ(Aggregate):
    """OFX section 9.2.3"""

    mail: MAIL


@final
@typed_init
class MAILRS(Aggregate):
    """OFX section 9.2.3"""

    mail: MAIL


@final
@typed_init
class MAILTRNRQ(TrnRq):
    """OFX section 9.2.3"""

    mailrq: MAILRQ


@final
@typed_init
class MAILTRNRS(TrnRs):
    """OFX section 9.2.3"""

    mailrs: MAILRS | None = None


@final
@typed_init
class MAILSYNCRQ(SyncRqList[MAILTRNRQ]):
    """OFX section 9.2.4"""

    incimages: bool
    usehtml: bool
    mailtrnrq: ClassVar = ListAggregate(MAILTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: MAILTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            incimages: bool,
            usehtml: bool,
        ) -> None: ...


@final
@typed_init
class MAILSYNCRS(SyncRsList[MAILTRNRS]):
    """OFX section 9.2.4"""

    mailtrnrs: ClassVar = ListAggregate(MAILTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: MAILTRNRS,
            token: str,
            lostsync: bool | None = None,
        ) -> None: ...


@final
@typed_init
class GETMIMERQ(Aggregate):
    """OFX section 9.3.1"""

    url: Annotated[str, Length(255)]


@final
@typed_init
class GETMIMERS(Aggregate):
    """OFX section 9.3.1"""

    url: Annotated[str, Length(255)]


@final
@typed_init
class GETMIMETRNRQ(TrnRq):
    """OFX section 9.3.2"""

    getmimerq: GETMIMERQ


@final
@typed_init
class GETMIMETRNRS(TrnRs):
    """OFX section 9.3.2"""

    getmimers: GETMIMERS | None = None


@final
@typed_init
class EMAILMSGSRQV1(Aggregate[MAILTRNRQ | GETMIMETRNRQ | MAILSYNCRQ]):
    """OFX section 9.4.1.1"""

    mailtrnrq: ClassVar = ListAggregate(MAILTRNRQ)
    getmimetrnrq: ClassVar = ListAggregate(GETMIMETRNRQ)
    mailsyncrq: ClassVar = ListAggregate(MAILSYNCRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: MAILTRNRQ | GETMIMETRNRQ | MAILSYNCRQ,
        ) -> None: ...


@final
@typed_init
class EMAILMSGSRSV1(Aggregate[MAILTRNRS | GETMIMETRNRS | MAILSYNCRS]):
    """OFX section 9.4.1.2"""

    mailtrnrs: ClassVar = ListAggregate(MAILTRNRS)
    getmimetrnrs: ClassVar = ListAggregate(GETMIMETRNRS)
    mailsyncrs: ClassVar = ListAggregate(MAILSYNCRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: MAILTRNRS | GETMIMETRNRS | MAILSYNCRS,
        ) -> None: ...


@final
@typed_init
class EMAILMSGSETV1(Aggregate):
    """OFX section 9.4.2"""

    msgsetcore: MSGSETCORE
    mailsup: bool
    getmimesup: bool


@final
@typed_init
class EMAILMSGSET(Aggregate):
    """OFX section 9.4.2"""

    emailmsgsetv1: EMAILMSGSETV1
