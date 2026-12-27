"""
Tests for ``OFXClient.request_profile()``'s on-disk profile cache.

``request_profile()`` caches each FI's profile (PROFRS), and sends the
cached profile's DTPROFUP with the next request.  A server whose profile
hasn't changed since then answers with STATUS code 1 and no PROFRS, and
the client returns the cached profile instead.
"""

# stdlib imports
import datetime
import tempfile
import unittest
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

# local imports
import test_models_msgsets as msgsets
import test_models_profile as profile

from ofxtools.Client import OFXClient
from ofxtools.header import make_header
from ofxtools.models.common import STATUS
from ofxtools.models.ofx import OFX
from ofxtools.models.profile import PROFMSGSRSV1
from ofxtools.utils import UTC

OLD = datetime.datetime(2001, 4, 1, tzinfo=UTC)
NEW = datetime.datetime(2002, 4, 1, tzinfo=UTC)


def profile_markup(code=0, dtprofup=OLD, profrs=True):
    """A serialized profile response, with this status code and DTPROFUP"""
    proftrnrs = profile.ProftrnrsTestCase.aggregate
    proftrnrs.status = STATUS(code=code, severity="INFO")
    if profrs:
        proftrnrs.profrs.dtprofup = dtprofup
    else:
        proftrnrs.profrs = None
    ofx = OFX(
        signonmsgsrsv1=msgsets.Signonmsgsrsv1TestCase.aggregate,
        profmsgsrsv1=PROFMSGSRSV1(proftrnrs),
    )
    return (
        str(make_header(version=220)) + ET.tostring(ofx.to_etree(), encoding="unicode")
    ).encode()


class RequestProfileCacheTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = patch("ofxtools.Client.DATADIR", Path(tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)

        self.client = OFXClient("https://example.com/ofx", org="FIORG", fid="FID")
        self.cachepath = Path(tmp.name) / "fiprofiles" / "FIORG-FID.profrs"

    def request(self, response, **kwargs):
        """
        Call ``request_profile()`` with the server answering ``response``.
        Return what it returns, and the DTPROFUP it sent.
        """
        with patch.object(
            self.client, "_request_profile", return_value=BytesIO(response)
        ) as _request_profile:
            result = self.client.request_profile(**kwargs)
        return result, _request_profile.call_args.kwargs["dtprofup"]

    def testNoCache(self):
        # With no cached profile, send no DTPROFUP, and cache the server's PROFRS
        markup = profile_markup()
        result, dtprofup = self.request(markup)
        self.assertIsNone(dtprofup)
        self.assertEqual(result.read(), markup)
        self.assertEqual(self.cachepath.read_bytes(), markup)

    def testNoPersist(self):
        result, _ = self.request(profile_markup(), persist=False)
        self.assertFalse(self.cachepath.exists())

    def testDryrun(self):
        # A dry run returns the request unsent, and doesn't touch the cache
        result, _ = self.request(b"<OFX>the serialized request</OFX>", dryrun=True)
        self.assertEqual(result.read(), b"<OFX>the serialized request</OFX>")
        self.assertFalse(self.cachepath.exists())

    def testCacheUpToDate(self):
        # Send the cached profile's DTPROFUP.  When the server answers that its
        # profile hasn't changed, return the cached profile, unchanged.
        cached = profile_markup(dtprofup=OLD)
        self.request(cached)

        result, dtprofup = self.request(profile_markup(code=1, profrs=False))
        self.assertEqual(dtprofup, OLD)
        self.assertEqual(result.read(), cached)
        self.assertEqual(self.cachepath.read_bytes(), cached)

    def testCacheOutOfDate(self):
        # When the server sends a newer profile, return it and cache it
        self.request(profile_markup(dtprofup=OLD))

        newer = profile_markup(dtprofup=NEW)
        result, dtprofup = self.request(newer)
        self.assertEqual(dtprofup, OLD)
        self.assertEqual(result.read(), newer)
        self.assertEqual(self.cachepath.read_bytes(), newer)

    def testCacheNewerThanServer(self):
        self.request(profile_markup(dtprofup=NEW))
        with self.assertRaisesRegex(ValueError, "newer than server's"):
            self.request(profile_markup(dtprofup=OLD))

    def testUpToDateWithoutCache(self):
        # The server says the client's profile is current, but it has none
        with self.assertRaisesRegex(ValueError, "required but not provided"):
            self.request(profile_markup(code=1, profrs=False))

    def testErrorStatus(self):
        with self.assertRaisesRegex(ValueError, "status code 2000"):
            self.request(profile_markup(code=2000, profrs=False))
        self.assertFalse(self.cachepath.exists())

    def testMissingProfrs(self):
        with self.assertRaisesRegex(ValueError, "missing PROFRS"):
            self.request(profile_markup(code=0, profrs=False))
        self.assertFalse(self.cachepath.exists())

    def testCachedProfileMissingProfrs(self):
        self.cachepath.parent.mkdir(parents=True)
        self.cachepath.write_bytes(profile_markup(code=1, profrs=False))
        with self.assertRaisesRegex(ValueError, "Cached profile .* missing PROFRS"):
            self.request(profile_markup())

    def testResultRewound(self):
        # The result is returned rewound, whichever path it took
        self.request(profile_markup())
        for response in (profile_markup(code=1, profrs=False), profile_markup()):
            with self.subTest(response=response[-60:]):
                result, _ = self.request(response)
                self.assertEqual(result.tell(), 0)


if __name__ == "__main__":
    unittest.main()
