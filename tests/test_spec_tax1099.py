"""
Examples - OFX Tax Extensions (Form 1099)
"""

# stdlib imports
import unittest
import warnings
import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal

# test imports
import base

# local imports
from ofxtools import models
from ofxtools.models.base import Aggregate, OFXSpecError
from ofxtools.utils import UTC, classproperty

# Common aggregates used across tests
STATUS = models.STATUS(code=0, severity="INFO")


SONRS = models.SONRS(
    status=STATUS,
    dtserver=datetime(2005, 10, 29, 10, 10, 3, tzinfo=UTC),
    language="ENG",
    dtprofup=datetime(2004, 10, 29, 10, 10, 3, tzinfo=UTC),
    dtacctup=datetime(2004, 10, 29, 10, 10, 3, tzinfo=UTC),
    fi=models.FI(org="NCH", fid="1001"),
)
SIGNONMSGSRSV1 = models.SIGNONMSGSRSV1(sonrs=SONRS)

PAYERADDR = models.PAYERADDR(
    payername1="Broker One",
    addr1="1111 MTV",
    city="PAYER CITY",
    state="CA",
    postalcode="12345-6789",
)


class Tax1099BTestCase(base.OfxTestCase, unittest.TestCase):
    """OFX Tax Extensions Section 2.2.11"""

    ofx = """
    <OFX>
        <SIGNONMSGSRSV1>
            <SONRS>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <DTSERVER>20051029101003.000[+0:UTC]</DTSERVER>
                <LANGUAGE>ENG</LANGUAGE>
                <DTPROFUP>20041029101003.000[+0:UTC]</DTPROFUP>
                <DTACCTUP>20041029101003.000[+0:UTC]</DTACCTUP>
                <FI>
                    <ORG>NCH</ORG>
                    <FID>1001</FID>
                </FI>
            </SONRS>
        </SIGNONMSGSRSV1>
        <TAX1099MSGSRSV1>
            <TAX1099TRNRS>
                <TRNUID>1001</TRNUID>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <TAX1099RS>
                    <TAX1099B_V100>
                        <SRVRTID>IMASRVRTID</SRVRTID>
                        <TAXYEAR>2018</TAXYEAR>
                        <EXTDBINFO_V100>
                            <PROCSUM_V100>
                            <FORM8949CODE>A</FORM8949CODE>
                            <ADJCODE>M</ADJCODE>
                            <SUMCOSTBASIS>1050.33</SUMCOSTBASIS>
                            <SUMSALESPR>1140.00</SUMSALESPR>
                            </PROCSUM_V100>
                                <PROCSUM_V100>
                                <FORM8949CODE>A</FORM8949CODE>
                                <ADJCODE>MW</ADJCODE>
                                <SUMCOSTBASIS>1270.00</SUMCOSTBASIS>
                                <SUMSALESPR>1200.00</SUMSALESPR>
                                <SUMADJAMT>100.00</SUMADJAMT>
                                <SUMDESCRIPTION> SHORT TERM WASH SALES</SUMDESCRIPTION>
                            </PROCSUM_V100>
                            <PROCDET_V100>
                                <DTAQD>20170910</DTAQD>
                                <DTSALE>20180618</DTSALE>
                                <SALEDESCRIPTION>12.3 DFA TAX MGD FUND</SALEDESCRIPTION>
                                <COSTBASIS>350.11</COSTBASIS>
                                <SALESPR>380.00</SALESPR>
                                <LONGSHORT>SHORT</LONGSHORT>
                                <NONCOVEREDSECURITY>N</NONCOVEREDSECURITY>
                                <BASISNOTSHOWN>Y</BASISNOTSHOWN>
                            </PROCDET_V100>
                            <PROCDET_V100>
                                <FORM8949CODE>A</FORM8949CODE>
                                <DTAQD>20170910</DTAQD>
                                <DTSALE>20180618</DTSALE>
                                <SALEDESCRIPTION>12.3 DFA TAX MGD FUND</SALEDESCRIPTION>
                                <COSTBASIS>350.11</COSTBASIS>
                                <SALESPR>380.00</SALESPR>
                            </PROCDET_V100>
                            <PROCDET_V100>
                                <FORM8949CODE>A</FORM8949CODE>
                                <DTAQD>20170910</DTAQD>
                                <DTSALE>20180618</DTSALE>
                                <SALEDESCRIPTION>12.3 DFA TAX MGD FUND</SALEDESCRIPTION>
                                <COSTBASIS>350.11</COSTBASIS>
                                <SALESPR>380.00</SALESPR>
                                <LONGSHORT>SHORT</LONGSHORT>
                            </PROCDET_V100>
                            <PROCDET_V100>
                                <FORM8949CODE>D</FORM8949CODE>
                                <DTAQD>20130910</DTAQD>
                                <DTSALE>20180618</DTSALE>
                                <SALEDESCRIPTION>14.3 DFA TAX FUND</SALEDESCRIPTION>
                                <COSTBASIS>350.11</COSTBASIS>
                                <SALESPR>238.00</SALESPR>
                            </PROCDET_V100>
                            <PROCDET_V100>
                                <FORM8949CODE>A</FORM8949CODE>
                                <DTAQD>20180121</DTAQD>
                                <DTSALE>20180201</DTSALE>
                                <SECNAME>Security #1</SECNAME>
                                <NUMSHRS>125</NUMSHRS>
                                <COSTBASIS>1050.00</COSTBASIS>
                                <SALESPR>1000.00</SALESPR>
                                <WASHSALE>Y</WASHSALE>
                                <WASHSALELOSSDISALLOWED>50.00</WASHSALELOSSDISALLOWED>
                            </PROCDET_V100>
                            <PROCDET_V100>
                                <FORM8949CODE>A</FORM8949CODE>
                                <DTAQD>20180121</DTAQD>
                                <DTSALE>20180201</DTSALE>
                                <SECNAME>Security #3</SECNAME>
                                <NUMSHRS>200</NUMSHRS>
                                <COSTBASIS>220.00</COSTBASIS>
                                <SALESPR>200.00</SALESPR>
                                <WASHSALELOSSDISALLOWED>50.00</WASHSALELOSSDISALLOWED>
                            </PROCDET_V100>
                        </EXTDBINFO_V100>
                        <PAYERADDR>
                            <PAYERNAME1>Broker One</PAYERNAME1>
                            <ADDR1>1111 MTV</ADDR1>
                            <CITY>PAYER CITY</CITY>
                            <STATE>CA</STATE>
                            <POSTALCODE>12345-6789</POSTALCODE>
                        </PAYERADDR>
                        <PAYERID>012345678</PAYERID>
                        <RECADDR>
                            <RECNAME1>Diane Jones</RECNAME1>
                            <ADDR1>7535 Santa Fe Rd</ADDR1>
                            <CITY>Recipient City</CITY>
                            <STATE>CA</STATE>
                            <POSTALCODE>9876-54321</POSTALCODE>
                        </RECADDR>
                        <RECID>****56789</RECID>
                        <RECACCT>1000002222</RECACCT>
                    </TAX1099B_V100>
                </TAX1099RS>
            </TAX1099TRNRS>
        </TAX1099MSGSRSV1>
    </OFX>
    """

    @classproperty
    @classmethod
    def aggregate(cls):
        procsum0 = models.PROCSUM_V100(
            form8949code="A",
            adjcode="M",
            sumcostbasis=Decimal("1050.33"),
            sumsalespr=Decimal("1140.00"),
        )

        procsum1 = models.PROCSUM_V100(
            form8949code="A",
            adjcode="MW",
            sumcostbasis=Decimal("1270.00"),
            sumsalespr=Decimal("1200.00"),
            sumadjamt=Decimal("100.00"),
            sumdescription="SHORT TERM WASH SALES",
        )

        procdet0 = models.PROCDET_V100(
            dtaqd=datetime(2017, 9, 10, tzinfo=UTC),
            dtsale=datetime(2018, 6, 18, tzinfo=UTC),
            saledescription="12.3 DFA TAX MGD FUND",
            costbasis=Decimal("350.11"),
            salespr=Decimal("380.00"),
            longshort="SHORT",
            noncoveredsecurity=False,
            basisnotshown=True,
        )

        procdet1 = models.PROCDET_V100(
            form8949code="A",
            dtaqd=datetime(2017, 9, 10, tzinfo=UTC),
            dtsale=datetime(2018, 6, 18, tzinfo=UTC),
            saledescription="12.3 DFA TAX MGD FUND",
            costbasis=Decimal("350.11"),
            salespr=Decimal("380.00"),
        )

        procdet2 = models.PROCDET_V100(
            form8949code="A",
            dtaqd=datetime(2017, 9, 10, tzinfo=UTC),
            dtsale=datetime(2018, 6, 18, tzinfo=UTC),
            saledescription="12.3 DFA TAX MGD FUND",
            costbasis=Decimal("350.11"),
            salespr=Decimal("380.00"),
            longshort="SHORT",
        )

        procdet3 = models.PROCDET_V100(
            form8949code="D",
            dtaqd=datetime(2013, 9, 10, tzinfo=UTC),
            dtsale=datetime(2018, 6, 18, tzinfo=UTC),
            saledescription="14.3 DFA TAX FUND",
            costbasis=Decimal("350.11"),
            salespr=Decimal("238.00"),
        )

        procdet4 = models.PROCDET_V100(
            form8949code="A",
            dtaqd=datetime(2018, 1, 21, tzinfo=UTC),
            dtsale=datetime(2018, 2, 1, tzinfo=UTC),
            secname="Security #1",
            numshrs=Decimal("125"),
            costbasis=Decimal("1050.00"),
            salespr=Decimal("1000.00"),
            washsale=True,
            washsalelossdisallowed=Decimal("50.00"),
        )

        procdet5 = models.PROCDET_V100(
            form8949code="A",
            dtaqd=datetime(2018, 1, 21, tzinfo=UTC),
            dtsale=datetime(2018, 2, 1, tzinfo=UTC),
            secname="Security #3",
            numshrs=Decimal("200"),
            costbasis=Decimal("220.00"),
            salespr=Decimal("200.00"),
            washsalelossdisallowed=Decimal("50.00"),
        )

        recaddr = models.RECADDR(
            recname1="Diane Jones",
            addr1="7535 Santa Fe Rd",
            city="Recipient City",
            state="CA",
            postalcode="9876-54321",
        )

        extdbinfo = models.EXTDBINFO_V100(
            procsum0,
            procsum1,
            procdet0,
            procdet1,
            procdet2,
            procdet3,
            procdet4,
            procdet5,
        )

        tax1099b = models.TAX1099B_V100(
            srvrtid="IMASRVRTID",
            taxyear=2018,
            extdbinfo_v100=extdbinfo,
            payeraddr=PAYERADDR,
            payerid="012345678",
            recaddr=recaddr,
            recid="****56789",
            recacct="1000002222",
        )

        return models.OFX(
            signonmsgsrsv1=SIGNONMSGSRSV1,
            tax1099msgsrsv1=models.TAX1099MSGSRSV1(
                models.TAX1099TRNRS(
                    trnuid="1001", status=STATUS, tax1099rs=models.TAX1099RS(tax1099b)
                )
            ),
        )


class FidirectdepositinfoTestCase(base.OfxTestCase, unittest.TestCase):
    """
    Sample request

    OFX Tax Extensions Section 2.3.1
    """

    ofx = """
    <OFX>
        <SIGNONMSGSRSV1>
            <SONRS>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <DTSERVER>20051029101003.000[+0:UTC]</DTSERVER>
                <LANGUAGE>ENG</LANGUAGE>
                <DTPROFUP>20041029101003.000[+0:UTC]</DTPROFUP>
                <DTACCTUP>20041029101003.000[+0:UTC]</DTACCTUP>
                <FI>
                    <ORG>NCH</ORG>
                    <FID>1001</FID>
                </FI>
            </SONRS>
        </SIGNONMSGSRSV1>
        <TAX1099MSGSRSV1>
            <TAX1099TRNRS>
                <TRNUID>1001</TRNUID>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <TAX1099RS>
                    <RECID>111423815</RECID>
                    <FIDIRECTDEPOSITINFO>
                        <FINAME_DIRECTDEPOSIT>Your FI name here</FINAME_DIRECTDEPOSIT>
                        <FIROUTINGNUM>122000247</FIROUTINGNUM>
                        <FIACCTNUM>080808080808</FIACCTNUM>
                    </FIDIRECTDEPOSITINFO>
                    <FIDIRECTDEPOSITINFO>
                        <FINAME_DIRECTDEPOSIT>Your FI name here</FINAME_DIRECTDEPOSIT>
                        <FIROUTINGNUM>933000247</FIROUTINGNUM>
                        <FIACCTNUM>090809080808</FIACCTNUM>
                        <FIACCOUNTNICKNAME>James’ nest egg</FIACCOUNTNICKNAME>
                    </FIDIRECTDEPOSITINFO>
                    <TAX1099B_V100>
                        <SRVRTID>IMASRVRTID</SRVRTID>
                        <TAXYEAR>2018</TAXYEAR>
                        <PAYERADDR>
                            <PAYERNAME1>Broker One</PAYERNAME1>
                            <ADDR1>1111 MTV</ADDR1>
                            <CITY>PAYER CITY</CITY>
                            <STATE>CA</STATE>
                            <POSTALCODE>12345-6789</POSTALCODE>
                        </PAYERADDR>
                        <PAYERID>012345678</PAYERID>
                        <RECID>****56789</RECID>
                    </TAX1099B_V100>
                </TAX1099RS>
            </TAX1099TRNRS>
        </TAX1099MSGSRSV1>
    </OFX>
    """

    @classproperty
    @classmethod
    def aggregate(cls):
        tax1099b = models.TAX1099B_V100(
            srvrtid="IMASRVRTID",
            taxyear=2018,
            payeraddr=PAYERADDR,
            payerid="012345678",
            recid="****56789",
        )

        dd0 = models.FIDIRECTDEPOSITINFO(
            finame_directdeposit="Your FI name here",
            firoutingnum="122000247",
            fiacctnum="080808080808",
        )
        dd1 = models.FIDIRECTDEPOSITINFO(
            finame_directdeposit="Your FI name here",
            firoutingnum="933000247",
            fiacctnum="090809080808",
            fiaccountnickname="James’ nest egg",
        )

        return models.OFX(
            signonmsgsrsv1=SIGNONMSGSRSV1,
            tax1099msgsrsv1=models.TAX1099MSGSRSV1(
                models.TAX1099TRNRS(
                    trnuid="1001",
                    status=STATUS,
                    tax1099rs=models.TAX1099RS(dd0, dd1, tax1099b, recid="111423815"),
                )
            ),
        )


class Tax1099RequestTestCase(base.OfxTestCase, unittest.TestCase):
    """
    Sample request

    OFX Tax Extensions Section 2.3.1
    """

    ofx = """
    <OFX>
        <SIGNONMSGSRQV1>
        <SONRQ>
            <DTCLIENT>20180130132510</DTCLIENT>
            <USERID>123456789</USERID>
            <USERPASS>money</USERPASS>
            <LANGUAGE>ENG</LANGUAGE>
            <APPID>TTWin</APPID>
            <APPVER>2018</APPVER>
        </SONRQ>
        </SIGNONMSGSRQV1>
        <TAX1099MSGSRQV1>
            <TAX1099TRNRQ>
            <TRNUID>12345</TRNUID>
            <TAX1099RQ>
                <RECID>123456789</RECID>
                <TAXYEAR>2018</TAXYEAR>
            </TAX1099RQ>
            </TAX1099TRNRQ>
        </TAX1099MSGSRQV1>
    </OFX>
    """

    @classproperty
    @classmethod
    def aggregate(cls):
        sonrq = models.SONRQ(
            dtclient=datetime(2018, 1, 30, 13, 25, 10, tzinfo=UTC),
            userid="123456789",
            userpass="money",
            language="ENG",
            appid="TTWin",
            appver="2018",
        )

        trnrq = models.TAX1099TRNRQ(
            trnuid="12345", tax1099rq=models.TAX1099RQ(2018, recid="123456789")
        )

        return models.OFX(
            signonmsgsrqv1=models.SIGNONMSGSRQV1(sonrq=sonrq),
            tax1099msgsrqv1=models.TAX1099MSGSRQV1(trnrq),
        )


class Tax1099ResponseDeniedTestCase(base.OfxTestCase, unittest.TestCase):
    """
    Sample response with unsuccessful sign-on due to invalid credentials.

    OFX Tax Extensions Section 2.3.2
    """

    ofx = """
    <OFX>
        <SIGNONMSGSRSV1>
            <SONRS>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <DTSERVER>20180127132510</DTSERVER>
                <LANGUAGE>ENG</LANGUAGE>
            </SONRS>
        </SIGNONMSGSRSV1>
        <TAX1099MSGSRSV1>
            <TAX1099TRNRS>
                <TRNUID>12345</TRNUID>
                <STATUS>
                    <CODE>14501</CODE>
                    <SEVERITY>ERROR</SEVERITY>
                    <MESSAGE>1099 Forms Unavailable for User</MESSAGE>
                </STATUS>
            </TAX1099TRNRS>
        </TAX1099MSGSRSV1>
    </OFX>
    """

    @classproperty
    @classmethod
    def aggregate(cls):
        sonrs = models.SONRS(
            status=STATUS,
            dtserver=datetime(2018, 1, 27, 13, 25, 10, tzinfo=UTC),
            language="ENG",
        )
        trnrs = models.TAX1099TRNRS(
            trnuid="12345",
            status=models.STATUS(
                code="14501",
                severity="ERROR",
                message="1099 Forms Unavailable for User",
            ),
        )
        return models.OFX(
            signonmsgsrsv1=models.SIGNONMSGSRSV1(sonrs=sonrs),
            tax1099msgsrsv1=models.TAX1099MSGSRSV1(trnrs),
        )


class Tax1099ResponseTestCase(base.OfxTestCase, unittest.TestCase):
    """
    Sample response with successful sign-on and two 1099 forms returned:
    one 1099-INT and one 1099-DIV.

    OFX Tax Extensions Section 2.3.3
    """

    ofx = """
    <OFX>
        <SIGNONMSGSRSV1>
            <SONRS>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <DTSERVER>20180130132510</DTSERVER>
                <LANGUAGE>ENG</LANGUAGE>
            </SONRS>
        </SIGNONMSGSRSV1>
        <TAX1099MSGSRSV1>
            <TAX1099TRNRS>
                <TRNUID>12345</TRNUID>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <TAX1099RS>
                    <RECID>123456789</RECID>
                    <TAX1099INT_V100>
                        <SRVRTID>2345</SRVRTID>
                        <TAXYEAR>2018</TAXYEAR>
                        <INTINCOME>3000.12</INTINCOME>
                        <FEDTAXWH>200.56</FEDTAXWH>
                        <PAYERADDR>
                            <PAYERNAME1>Charles Schwab</PAYERNAME1>
                            <ADDR1>123 Schwab Way</ADDR1>
                            <CITY>Philadelphia</CITY>
                            <STATE>PA</STATE>
                            <POSTALCODE>26433</POSTALCODE>
                        </PAYERADDR>
                        <PAYERID>2331243</PAYERID>
                        <RECADDR>
                            <RECNAME1>Mr Investor</RECNAME1>
                            <ADDR1>464 Investor Way</ADDR1>
                            <CITY>Mountain View</CITY>
                            <STATE>CA</STATE>
                            <POSTALCODE>96433</POSTALCODE>
                        </RECADDR>
                        <RECID>123456789</RECID>
                        <RECACCT>12345</RECACCT>
                    </TAX1099INT_V100>
                    <TAX1099DIV_V100>
                        <SRVRTID>2346</SRVRTID>
                        <TAXYEAR>2018</TAXYEAR>
                        <TOTCAPGAIN>34000</TOTCAPGAIN>
                        <P28GAIN>34000</P28GAIN>
                        <PAYERADDR>
                            <PAYERNAME1>Charles Schwab</PAYERNAME1>
                            <ADDR1>123 Schwab Way</ADDR1>
                            <CITY>Philadelphia</CITY>
                            <STATE>PA</STATE>
                            <POSTALCODE>26433</POSTALCODE>
                        </PAYERADDR>
                        <PAYERID>2331243</PAYERID>
                        <RECADDR>
                            <RECNAME1>Mr Investor</RECNAME1>
                            <ADDR1>464 Investor Way</ADDR1>
                            <CITY>Mountain View</CITY>
                            <STATE>CA</STATE>
                            <POSTALCODE>96433</POSTALCODE>
                        </RECADDR>
                        <RECID>123456789</RECID>
                        <RECACCT>12345</RECACCT>
                    </TAX1099DIV_V100>
                </TAX1099RS>
            </TAX1099TRNRS>
        </TAX1099MSGSRSV1>
    </OFX>
    """

    @classproperty
    @classmethod
    def aggregate(cls):
        sonrs = models.SONRS(
            status=STATUS,
            dtserver=datetime(2018, 1, 30, 13, 25, 10, tzinfo=UTC),
            language="ENG",
        )

        payeraddr = models.PAYERADDR(
            payername1="Charles Schwab",
            addr1="123 Schwab Way",
            city="Philadelphia",
            state="PA",
            postalcode="26433",
        )

        recaddr = models.RECADDR(
            recname1="Mr Investor",
            addr1="464 Investor Way",
            city="Mountain View",
            state="CA",
            postalcode="96433",
        )

        tax1099int = models.TAX1099INT_V100(
            srvrtid="2345",
            taxyear=2018,
            intincome=Decimal("3000.12"),
            fedtaxwh=Decimal("200.56"),
            payeraddr=payeraddr,
            payerid="2331243",
            recaddr=recaddr,
            recid="123456789",
            recacct="12345",
        )

        tax1099div = models.TAX1099DIV_V100(
            srvrtid="2346",
            taxyear=2018,
            totcapgain=Decimal("34000"),
            p28gain=Decimal("34000"),
            payeraddr=payeraddr,
            payerid="2331243",
            recaddr=recaddr,
            recid="123456789",
            recacct="12345",
        )

        trnrs = models.TAX1099TRNRS(
            trnuid="12345",
            status=STATUS,
            tax1099rs=models.TAX1099RS(tax1099int, tax1099div, recid="123456789"),
        )

        return models.OFX(
            signonmsgsrsv1=models.SIGNONMSGSRSV1(sonrs=sonrs),
            tax1099msgsrsv1=models.TAX1099MSGSRSV1(trnrs),
        )


class Tax1099ValidationTestCase(unittest.TestCase):
    """Error-path tests for tax1099 validate_args() overrides."""

    def test_tax1099misc_sttaxwh_requires_payerstate(self):
        with self.assertRaises(ValueError):
            models.TAX1099MISC_V100(
                srvrtid="1",
                taxyear=2023,
                sttaxwh=100,
                payeraddr=PAYERADDR,
                payerid="123",
            )

    def test_tax1099r_irasepsimp_required_with_grossdist(self):
        with self.assertRaises(ValueError):
            models.TAX1099R_V100(
                srvrtid="1",
                taxyear=2023,
                grossdist=True,
                payeraddr=PAYERADDR,
                payerid="123",
            )

    def test_tax1099rs_requires_at_least_one_form(self):
        with self.assertRaises(ValueError):
            models.TAX1099RS(recid="123456789")

    def test_tax1099msgsrqv1_requires_at_least_one_trnrq(self):
        with self.assertRaises(ValueError):
            models.TAX1099MSGSRQV1()

    def test_tax1099msgsrsv1_requires_at_least_one_trnrs(self):
        with self.assertRaises(ValueError):
            models.TAX1099MSGSRSV1()


if __name__ == "__main__":
    unittest.main()


class Tax1099ElementNamesTestCase(unittest.TestCase):
    """Elements named as in the OFX Tax Extension spec (2026.0)"""

    payeraddr = (
        "<PAYERADDR><PAYERNAME1>Broker One</PAYERNAME1><ADDR1>1111 MTV</ADDR1>"
        "<CITY>PAYER CITY</CITY><STATE>CA</STATE><POSTALCODE>12345-6789</POSTALCODE>"
        "</PAYERADDR>"
    )

    def parse(self, xml):
        with warnings.catch_warnings():
            # An unknown tag would be skipped with a warning; fail instead
            warnings.simplefilter("error")
            return models.Aggregate.from_etree(ET.fromstring(xml))

    def tags(self, aggregate):
        return [child.tag for child in aggregate.to_etree()]

    def test_tax1099misc(self):
        misc = self.parse(
            "<TAX1099MISC_V100><SRVRTID>1</SRVRTID><TAXYEAR>2026</TAXYEAR>"
            "<FEDTAXWH>12.34</FEDTAXWH><PAYER5KSALES>Y</PAYER5KSALES>"
            f"{self.payeraddr}<PAYERID>123</PAYERID></TAX1099MISC_V100>"
        )
        self.assertEqual(misc.fedtaxwh, Decimal("12.34"))
        self.assertIs(misc.payer5ksales, True)
        self.assertIn("FEDTAXWH", self.tags(misc))
        self.assertIn("PAYER5KSALES", self.tags(misc))

    def test_tax1099r(self):
        r = self.parse(
            "<TAX1099R_V100><SRVRTID>1</SRVRTID><TAXYEAR>2026</TAXYEAR>"
            "<NETUNAPEMP>5.00</NETUNAPEMP><DISTCODE>7</DISTCODE>"
            "<PERTOTDIST>50.0</PERTOTDIST>"
            f"{self.payeraddr}<PAYERID>123</PAYERID></TAX1099R_V100>"
        )
        self.assertEqual(r.netunapemp, Decimal("5.00"))
        self.assertEqual(r.pertotdist, Decimal("50.0"))
        self.assertIn("NETUNAPEMP", self.tags(r))
        self.assertIn("PERTOTDIST", self.tags(r))
        # Non-employee compensation isn't a 1099-R field
        self.assertNotIn("nonempcomp", models.TAX1099R_V100.spec)

    def test_deprecated_names(self):
        misc = models.TAX1099MISC_V100(
            srvrtid="1",
            taxyear=2026,
            fedtaxwh=Decimal("12.34"),
            payeraddr=PAYERADDR,
            payerid="123",
        )
        with self.assertWarnsRegex(DeprecationWarning, "use fedtaxwh"):
            self.assertEqual(misc.federaltaxwh, Decimal("12.34"))
        r = models.TAX1099R_V100(
            srvrtid="1",
            taxyear=2026,
            netunapemp=Decimal("5"),
            distcode="7",
            pertotdist=Decimal("50"),
            payeraddr=PAYERADDR,
            payerid="123",
        )
        with self.assertWarnsRegex(DeprecationWarning, "use netunapemp"):
            self.assertEqual(r.netunapmp, Decimal("5"))
        with self.assertWarnsRegex(DeprecationWarning, "use pertotdist"):
            self.assertEqual(r.pertodist, Decimal("50"))


class Tax1099ParseTestCase(unittest.TestCase):
    """Valid OFX that used to fail to parse, per the OFX Tax schema (2026.1)"""

    payeraddr = Tax1099ElementNamesTestCase.payeraddr
    trailer = f"{payeraddr}<PAYERID>123</PAYERID>"

    @staticmethod
    def addlstate(code, amount):
        return (
            f"<ADDLSTATETAXWHAGG><STATECODE>{code}</STATECODE>"
            f"<STATETAXWHELD>{amount}</STATETAXWHELD></ADDLSTATETAXWHAGG>"
        )

    @staticmethod
    def origstate(code):
        return f"<ORIGSTATE><ORIGSTATECODE>{code}</ORIGSTATECODE></ORIGSTATE>"

    parse = Tax1099ElementNamesTestCase.parse
    tags = Tax1099ElementNamesTestCase.tags

    def test_tax1099r_types(self):
        r = self.parse(
            "<TAX1099R_V100><SRVRTID>1</SRVRTID><TAXYEAR>2026</TAXYEAR>"
            "<GROSSDIST>1234.56</GROSSDIST><TAXAMTND>Y</TAXAMTND>"
            "<DISTCODE>7</DISTCODE><IRASEPSIMP>N</IRASEPSIMP>"
            f"{self.trailer}</TAX1099R_V100>"
        )
        self.assertEqual(r.grossdist, Decimal("1234.56"))
        self.assertIs(r.taxamtnd, True)
        self.assertEqual(r.distcode, "7")
        self.assertEqual(self.tags(r).count("DISTCODE"), 1)

    def test_tax1099r_distcodes(self):
        r = self.parse(
            "<TAX1099R_V100><SRVRTID>1</SRVRTID><TAXYEAR>2026</TAXYEAR>"
            "<DISTCODE>7</DISTCODE><DISTCODE>B</DISTCODE>"
            f"<IRASEPSIMP>N</IRASEPSIMP>{self.trailer}</TAX1099R_V100>"
        )
        self.assertEqual(r.distcode, "7B")
        elem = r.to_etree()
        tags = [child.tag for child in elem]
        # One DISTCODE per code, where DISTCODE goes
        index = tags.index("DISTCODE")
        self.assertEqual(
            tags[index : index + 3], ["DISTCODE", "DISTCODE", "IRASEPSIMP"]
        )
        self.assertEqual([e.text for e in elem.findall("DISTCODE")], ["7", "B"])

    def test_tax1099int_addlstates(self):
        int_ = self.parse(
            "<TAX1099INT_V100><SRVRTID>1</SRVRTID><TAXYEAR>2026</TAXYEAR>"
            "<INTINCOME>10.00</INTINCOME>"
            f"{self.origstate('CA')}"
            f"{self.addlstate('CA', '1.00')}{self.addlstate('NY', '2.00')}"
            f"{self.trailer}</TAX1099INT_V100>"
        )
        self.assertEqual(len(int_), 3)
        # Each list attr's items are written where it's declared
        tags = self.tags(int_)
        self.assertEqual(tags.count("ADDLSTATETAXWHAGG"), 2)
        self.assertLess(tags.index("ORIGSTATE"), tags.index("ADDLSTATETAXWHAGG"))
        self.assertLess(tags.index("ADDLSTATETAXWHAGG"), tags.index("PAYERADDR"))

    def test_tax1099div_origstates_and_addlstates(self):
        div = self.parse(
            "<TAX1099DIV_V100><SRVRTID>1</SRVRTID><TAXYEAR>2026</TAXYEAR>"
            "<ORDDIV>10.00</ORDDIV>"
            "<FORINCOME><COUNTRYSTRING>Canada</COUNTRYSTRING></FORINCOME>"
            f"{self.origstate('CA')}{self.origstate('NY')}"
            f"{self.addlstate('CA', '1.00')}{self.addlstate('NY', '2.00')}"
            f"{self.trailer}<RECID>456</RECID></TAX1099DIV_V100>"
        )
        self.assertEqual(len(div), 5)
        tags = self.tags(div)
        self.assertEqual(tags.count("ORIGSTATE"), 2)
        self.assertEqual(tags.count("ADDLSTATETAXWHAGG"), 2)
        # In the schema's order, not all list items at the first list attr
        self.assertLess(tags.index("FORINCOME"), tags.index("ORIGSTATE"))
        self.assertLess(tags.index("ORIGSTATE"), tags.index("ADDLSTATETAXWHAGG"))
        self.assertLess(tags.index("ADDLSTATETAXWHAGG"), tags.index("PAYERADDR"))

    def test_tax1099oid_addlstates(self):
        oid = self.parse(
            "<TAX1099OID_V100><SRVRTID>1</SRVRTID><TAXYEAR>2026</TAXYEAR>"
            f"{self.addlstate('CA', '1.00')}{self.addlstate('NY', '2.00')}"
            f"{self.trailer}</TAX1099OID_V100>"
        )
        self.assertEqual(len(oid), 2)

    def test_recaddr_optional_fields(self):
        recaddr = self.parse(
            "<RECADDR><RECNAME1>Recipient</RECNAME1><ADDR1>1 Main St</ADDR1>"
            "<COUNTRYSTRING>Canada</COUNTRYSTRING></RECADDR>"
        )
        self.assertIsNone(recaddr.city)
        self.assertIsNone(recaddr.postalcode)

    def test_mutexes_count_list_items(self):
        # STTAXWH and ADDLSTTAXWHAGG are alternatives
        addl = models.ADDLSTTAXWHAGG(sttaxwh=Decimal("1"), payerstate="CA")
        with self.assertRaises(OFXSpecError):
            models.TAX1099MISC_V100(
                addl,
                srvrtid="1",
                taxyear=2026,
                sttaxwh=Decimal("1"),
                payerstate="CA",
                payeraddr=PAYERADDR,
                payerid="123",
            )
        # STATECODE and ADDLSTATETAXWHAGG likewise
        addlstate = models.ADDLSTATETAXWHAGG(statecode="CA", statetaxwheld=Decimal("1"))
        with self.assertRaises(OFXSpecError):
            models.TAX1099INT_V100(
                addlstate,
                srvrtid="1",
                taxyear=2026,
                statecode="NY",
                payeraddr=PAYERADDR,
                payerid="123",
            )


class FidirectdepositinfoRoutingNumberTestCase(unittest.TestCase):
    def test_leading_zero(self):
        # A routing number is text: its leading zero is kept
        elem = ET.fromstring(
            "<FIDIRECTDEPOSITINFO><FINAME_DIRECTDEPOSIT>Bank</FINAME_DIRECTDEPOSIT>"
            "<FIROUTINGNUM>021000021</FIROUTINGNUM><FIACCTNUM>1</FIACCTNUM>"
            "</FIDIRECTDEPOSITINFO>"
        )
        info = Aggregate.from_etree(elem)
        self.assertEqual(info.firoutingnum, "021000021")
        self.assertEqual(info.to_etree().find("FIROUTINGNUM").text, "021000021")
