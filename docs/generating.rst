.. _generating:

Generating OFX
==============
Creating your own OFX requests or responses - as would be needed for, say,
a Python-powered OFX server - is fairly straightforward.  However, you will
need to be familiar with the OFX spec.  ``ofxtools`` validates individual
nodes in the hierarchy, but does not verify compliant sequence order and does
not validate against a DTD.

Don't forget to make datetimes timezone-aware.

The models' constructors take each element as a keyword argument, and list
items (e.g. the transactions in a ``BANKTRANLIST``) as positional arguments.  Type
checkers such as mypy and pyright check these arguments against the models'
annotations, except for the keyword arguments of models that hold list items.
Values are also converted and validated when the models are created.

As an example, we'll create a trivial bank statement response.  You can follow
along in section 11.4.2.2 of the OFX spec.

.. code:: python

    In [1]: from ofxtools.models import *
    In [2]: from ofxtools.utils import UTC
    In [3]: from decimal import Decimal
    In [4]: from datetime import datetime
    In [5]: ledgerbal = LEDGERBAL(balamt=Decimal('150.65'),
       ...:                       dtasof=datetime(2015, 1, 1, tzinfo=UTC))
    In [6]: acctfrom = BANKACCTFROM(bankid='123456789',
       ...:                         acctid='23456', accttype='CHECKING')  # OFX Section 11.3.1
    In [7]: stmtrs = STMTRS(curdef='USD', bankacctfrom=acctfrom,
       ...:                 ledgerbal=ledgerbal) 

Now wrap the statement in the required OFX transaction and message-set containers.
A message set holds its transaction wrappers as list items, which are passed
positionally.

.. code:: python

    In [8]: status = STATUS(code=0, severity='INFO')
    In [9]: stmttrnrs = STMTTRNRS(trnuid='5678', status=status, stmtrs=stmtrs)
    In [10]: bankmsgsrs = BANKMSGSRSV1(stmttrnrs)
    In [11]: fi = FI(org='Illuminati', fid='666')  # Required for Quicken compatibility
    In [12]: sonrs = SONRS(status=status,
        ...:               dtserver=datetime(2015, 1, 2, 17, tzinfo=UTC),
        ...:               language='ENG', fi=fi)
    In [13]: signonmsgs = SIGNONMSGSRSV1(sonrs=sonrs)
    In [14]: ofx = OFX(signonmsgsrsv1=signonmsgs, bankmsgsrsv1=bankmsgsrs)

That completes the OFX message body.  To serialize it, we transform the
``ofxtools.models`` structure back into an instance of
``xml.etree.ElementTree.ElementTree``.

.. code:: python

    In [15]: import xml.etree.ElementTree as ET
    In [16]: root = ofx.to_etree()
    In [17]: message = ET.tostring(root).decode()
    In [18]: message
    Out[18]: '<OFX><SIGNONMSGSRSV1><SONRS><STATUS><CODE>0</CODE><SEVERITY>INFO</SEVERITY></STATUS><DTSERVER>20150102170000.000[+0:UTC]</DTSERVER><LANGUAGE>ENG</LANGUAGE><FI><ORG>Illuminati</ORG><FID>666</FID></FI></SONRS></SIGNONMSGSRSV1><BANKMSGSRSV1><STMTTRNRS><TRNUID>5678</TRNUID><STATUS><CODE>0</CODE><SEVERITY>INFO</SEVERITY></STATUS><STMTRS><CURDEF>USD</CURDEF><BANKACCTFROM><BANKID>123456789</BANKID><ACCTID>23456</ACCTID><ACCTTYPE>CHECKING</ACCTTYPE></BANKACCTFROM><LEDGERBAL><BALAMT>150.65</BALAMT><DTASOF>20150101000000.000[+0:UTC]</DTASOF></LEDGERBAL></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>'

One last step - we need to prepend an OFX header, and encode the whole as
the header declares.  ``serialize()`` does both.

.. code:: python

    In [19]: from ofxtools.header import make_header
    In [20]: from ofxtools.writer import serialize
    In [21]: header = make_header(version=220)
    In [22]: str(header)
    Out[22]: '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\r\n<?OFX OFXHEADER="200" VERSION="220" SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"?>\r\n'
    In [23]: response = serialize(ofx, header)
    In [24]: response
    Out[24]: b'<?xml version="1.0" encoding="UTF-8" standalone="no"?>\r\n<?OFX OFXHEADER="200" VERSION="220" SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"?>\r\n<OFX><SIGNONMSGSRSV1><SONRS><STATUS><CODE>0</CODE><SEVERITY>INFO</SEVERITY></STATUS><DTSERVER>20150102170000.000[+0:UTC]</DTSERVER><LANGUAGE>ENG</LANGUAGE><FI><ORG>Illuminati</ORG><FID>666</FID></FI></SONRS></SIGNONMSGSRSV1><BANKMSGSRSV1><STMTTRNRS><TRNUID>5678</TRNUID><STATUS><CODE>0</CODE><SEVERITY>INFO</SEVERITY></STATUS><STMTRS><CURDEF>USD</CURDEF><BANKACCTFROM><BANKID>123456789</BANKID><ACCTID>23456</ACCTID><ACCTTYPE>CHECKING</ACCTTYPE></BANKACCTFROM><LEDGERBAL><BALAMT>150.65</BALAMT><DTASOF>20150101000000.000[+0:UTC]</DTASOF></LEDGERBAL></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>'

Hand that to your HTTP server, and off you go.


Encodings
---------
``serialize()`` writes the body in the encoding the header declares.  For
OFXv1, that's the header's ``ENCODING`` and ``CHARSET``: ``ENCODING:UTF-8``
means UTF-8, and for ``ENCODING:USASCII``, ``CHARSET`` names the code page,
``1252`` or ``ISO-8859-1``, or ``NONE`` for ASCII, the default.  For OFXv2,
it's the XML declaration's ``encoding``, UTF-8 by default.

.. code:: python

    In [25]: serialize(ofx, make_header(version=102, charset='1252'))

OFX 1.6 section 5.1 says "Servers must respond with the encoding and
character set requested by the client."  To answer a request, make the
response's header from the request's:

.. code:: python

    In [26]: from ofxtools import OFXTree
        ...: parser = OFXTree()
    In [27]: parser.parse(request)
    In [28]: rq = parser.header
    In [29]: if rq.version < 200:
        ...:     header = make_header(version=rq.version, encoding=rq.encoding,
        ...:                          charset=rq.charset)
        ...: else:
        ...:     header = make_header(version=rq.version, encoding=rq.encoding)

For OFXv2, a character the encoding doesn't have is written as an XML
character reference, such as ``&#8364;`` for the euro sign in ASCII.  OFXv1
has none: ``serialize()`` raises ``UnicodeEncodeError``, naming the element.
Declare an encoding that has the character, such as ``ENCODING:UTF-8``.

``prettyprint=True`` puts each element on its own line, indented.  With
``close_elements=False``, OFXv1 leaves are written without end tags, as some
servers want; OFXv2 requires them.

Web Connect files
-----------------
Quicken and QuickBooks import OFX files that a bank's website offers for
download ("Web Connect"), as ``.qfx`` or ``.qbo`` files.  Intuit's extensions
to the sign-on response say which institution a file is from: ``<INTU.BID>``,
an ID that Intuit assigns, and ``<INTU.USERID>``, the user ID for the data.
They're ``SONRS``'s ``intu_bid`` and ``intu_userid``, written after the
spec's elements:

.. code:: python

    In [30]: sonrs = SONRS(status=status, dtserver=datetime(2015, 1, 2, 17, tzinfo=UTC),
        ...:               language='ENG', fi=fi, intu_bid='12345', intu_userid='jdoe')

Use the ID Intuit assigned the institution; the importers check it.
