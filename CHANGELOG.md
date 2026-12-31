# Changelog

Changes that users of ofxtools would notice, newest first.  Each release's
section is also its release notes on GitHub, followed there by the list of
pull requests GitHub generates.

## Unreleased

## [1.7.0](https://github.com/csingley/ofxtools/releases/tag/1.7.0) – 2026-12-30

### Highlights

- **Generate OFX, as a server or for Web Connect files.** `ofxtools.writer.serialize()` writes a model under a header, in the encoding the header declares, as OFX asks of servers. `make_header()` can declare a request's encoding, to answer in it. `SONRS` reads and writes Intuit's `INTU.BID`, which Quicken and QuickBooks check in Web Connect files. `docs/generating.rst` walks through writing one. (#289, #290, #291)
- **Writing OFXv1 is linear time:** a statement with 80,000 transactions takes 0.2 seconds, not 23. (#289)
- **Read the upgrade note:** `OFXClient` no longer sends characters that aren't ASCII under an OFXv1 header that declares ASCII. Set `charset` or `encoding` if your password or other request text needs them. (#289)

### Upgrade notes

- **`OFXClient` writes a request in the encoding its header declares.** An OFXv1 header declares `ENCODING:USASCII` and `CHARSET:NONE` by default, which is ASCII, so a request with other characters, such as a password with `ä`, now raises `UnicodeEncodeError`, naming the element. It used to be sent as UTF-8 under a header declaring ASCII. Pass `OFXClient(charset="1252")`, or `encoding="UTF-8"`, for an encoding that has the character and that the bank reads; for `ofxget`, `--charset 1252` or `--encoding UTF-8`, or `charset = 1252` in `ofxget.cfg`. OFXv2 requests are UTF-8 as before. (#289)

### Added

- `ofxtools.writer.serialize(ofx, header)`: the OFX file for a model, such as a response a server sends, under a header from `make_header()`, with the body in the encoding the header declares, as OFX 1.6 section 5.1 asks of servers. For OFXv2, a character that encoding doesn't have is written as an XML character reference; for OFXv1, which has none, it raises `UnicodeEncodeError`. `prettyprint` and `close_elements` format it as `OFXClient`'s do. (#289) It raises `OFXSpecError` for a statement response that gives two of an account's transactions, or closing statements, the same `FITID`, as OFX 1.6 section 3.2.3 requires them to be unique within an account; files with duplicates are still read. `docs/generating.rst` shows how to write a Web Connect file for Quicken or QuickBooks. (#291)
- `make_header(encoding=…, charset=…)`, `OFXClient(encoding=…, charset=…)`, and `ofxget --encoding` and `--charset`: the OFXv1 header's `ENCODING` and `CHARSET`, or the OFXv2 XML declaration's `encoding`. `OFXHeaderV2.encoding` is the XML declaration's encoding, read by `parse_header()` and written by `str()`, so a response's header can declare the encoding of the request's. (#289)
- `SONRS.intu_bid` and `SONRS.intu_userid`: Intuit's `<INTU.BID>` and `<INTU.USERID>`, which Quicken and QuickBooks need in a Web Connect file. They're read and written instead of being skipped with a `PrivateTagWarning`, wherever they are in `SONRS`. Other extensions' tags, such as `<INTU.BANKID>`, are still skipped. (#290)

### Fixed

- `tostring_unclosed_elements()` takes linear time. It took quadratic time in the number of elements in an aggregate: 23 seconds to write an OFXv1 statement with 80,000 transactions, now 0.2 seconds. (#289)
- `ofxget --write` with an empty value, such as `--org ""`, clears the value saved in `ofxget.cfg` or given by the library's `fi.cfg`, by writing `org =` for the server. It used to leave the old value, so it came back on the next command. Account numbers, such as `--checking`, still can't be cleared from the command line. (#287)

## [1.6.0](https://github.com/csingley/ofxtools/releases/tag/1.6.0) – 2026-12-30

### Highlights

- **Passwords no longer appear in DEBUG logs,** from `OFXClient` or `ofxget -vv`. Logs written by earlier versions may contain them: see Security below. (#277)
- **The parser reads OFX as the spec, SGML and XML define it.** Malformed OFX raises `ParseError` with the line and column in the file, instead of being skipped or misread. Character references such as `&#233;` are decoded. The body is decoded in the encoding its header declares, and `OFXTree.parse(encoding=…)` reads a file whose header gets it wrong. (#279, #280, #284)
- **Securities identifiers are checked as their standards say,** with `CUSIP`, `ISIN` and `SEDOL` objects, `isin2cusip()` and `isin2sedol()`, and `strict=True` to reject lowercase. (#274, #275, #276)
- **Read the upgrade notes:** malformed files that used to parse now raise errors, and some files decode differently.

### Security

- **Passwords no longer appear in logs.** At DEBUG level, `OFXClient` logged each request with the password in `USERPASS`, and `ofxget` logged its arguments, including `--password` or a `password` from `ofxget.cfg`. DEBUG is what `ofxget -vv` turns on, and what a program gets if it enables DEBUG logging for ofxtools. Other secrets in requests, such as `USERKEY` and `AUTHTOKEN`, are hidden too. (#277)

  **Logs written that way may contain bank passwords.** Delete them, and change any password that was in a log you shared, for example in a GitHub issue.
- **The parser no longer logs each element's text** at DEBUG level, which included account numbers and balances. (#280)
- **Parse errors cut each piece of data they quote to 40 characters.** Some quoted text, tags or references whole, and error messages end up in logs and bug reports. (#280)
- **OFX header errors no longer quote the file.** An invalid header raised `OFXHeaderError` with the header in its message, and for OFXv2 the whole file, statement and all; error messages end up in logs and bug reports. They now quote at most 40 characters of the file, or 80 of the message for a value that fails validation. (#279)

### Upgrade notes

- **The body is decoded as the OFX spec says.** An OFXv1 header's `ENCODING:UTF-8` means UTF-8, whatever its `CHARSET` says: OFX 1.6 section 5.1 says "UTF-8 ignores the character set per se". It was read in the `CHARSET`'s code page, so a file declaring `ENCODING:UTF-8` and `CHARSET:1252` was read as cp1252. For `ENCODING:USASCII`, `CHARSET` still names the code page. An OFXv2 body is decoded in the encoding its XML declaration gives, as OFX 2.2 section 5.1 says, and in UTF-8 without one; it was always read as UTF-8. ASCII, from `CHARSET:NONE` or the XML declaration, is still read as UTF-8, which reads any ASCII file the same way. For a file that doesn't follow its header, pass `encoding=`. (#284)
- **Malformed OFX raises `ParseError`.** The parser used to skip or misnest some malformed input without warning: text that doesn't follow a start tag, lowercase tag names, tags with attributes, a space before the name, or whitespace other than ASCII's, a `<` that doesn't start a tag, an end tag that doesn't match the open aggregate, an aggregate that is never closed, and a second root element. For example, a statement missing `</BANKTRANLIST>` put its balance inside the transaction list. All of these now raise `ParseError`, and errors that came out as `IndexError` are `ParseError` too. The error gives the line and column in the file. (A `TreeBuilder` you make yourself counts from the start of the body, unless given `line` and `column`.) An SGML element with no value is a leaf that ends at the next tag only if the models read it as a leaf, as with `<MEMO><NAME>x`. Any other element with no value, such as a private tag `<X.FOO>` the models don't know, needs its end tag, `</X.FOO>`. (#280)
- **The parser decodes entity references, not `Types.String`.** Text such as `AT&amp;T` still comes out as `AT&T`. A `str` you pass to a model yourself is no longer unescaped, and text from another parser passed to `OFXTree.parse(parser=…)` is no longer decoded twice. CDATA is no longer decoded either: `<![CDATA[AT&amp;T]]>` stays `AT&amp;T`, as XML defines it. (#280)
- **Whitespace around a value is stripped from CDATA too,** as it always was from text: `<![CDATA[ x ]]>` reads as `x`. A value that's only whitespace, such as `&nbsp;`, is no value: the element's text is `None`, as for `<MEMO></MEMO>`. (#280)
- **`TreeBuilder`'s internals are gone,** such as its `regex` attribute, and `feed()` takes the whole OFX body in one call; a second call raises `RuntimeError`. It's still a subclass of ElementTree's `TreeBuilder`, and `feed()` still builds the tree with `start()`, `data()` and `end()`, so a subclass that overrides them keeps working, as long as it doesn't rely on the internals. (#280)
- **`tostring_unclosed_elements()` writes an element with no children, and no text or only whitespace, with its end tag,** as `<TAG></TAG>`. Without it, SGML reads what follows as the element's contents. (#280)
- **The log goes to stderr, not stdout.** `ofxget` writes the OFX it downloads to stdout, so `ofxget stmt … -v > stmt.ofx` put the log into the OFX file. A `logging.json` that is still the old default is updated automatically. If you've changed yours, set its console handler's `stream` to `"ext://sys.stderr"` yourself. (#277)
- **Lowercase securities identifiers raise a `SecurityIdentifierWarning`.** The standards use only uppercase letters. Lowercase in a CUSIP, ISIN, SEDOL or country code is still converted to uppercase, so results don't change, but each lowercase input now warns. Pass `strict=True` to treat lowercase as invalid instead. If you turn warnings into errors, lowercase input now raises, even from `validate_cusip()` and the other validators. (#276)
- **`cusip2isin()` and `sedol2isin()` check `nation`.** They raise `ValueError` for a country whose ISINs don't contain a CUSIP or SEDOL. For example, `cusip2isin("037833100", nation="DE")` returned `"DE0378331005"`, which can't be a real ISIN. Their defaults are still `"US"` and `"GB"`: pass `nation` for any other country, such as `"CA"` for a Canadian CUSIP. (#276)
- **SEDOLs containing U are invalid**, as the standard never uses vowels. Before, only A, E, I and O were rejected. (#275)
- **`validate_cusip()` and `validate_isin()` return `False` for any invalid `str`**, instead of raising `ValueError` for characters such as `"-"` or `" "`. (#272, thanks @ScrolListry)
- **`nextBizDay()` and `settleDate()` count from the New York date of an aware `datetime`.** A UTC timestamp for an evening trade in New York used to count from the next day. The result keeps the caller's time and time zone. On Windows, ofxtools now depends on `tzdata`. (#271)
- **`OFXHeaderBase` is gone, and so is `OFXHeaderV2.regex`.** Each header class has its own `parse()`; `OFXHeaderBase`, which wasn't exported, was left with nothing to share. (#279)
- **An OFX header must be where the header belongs.** An OFXv1 header must start the file, after any blank lines and indentation, and an OFXv2 `<?OFX …?>` declaration must come right after the XML declaration, which may now be indented too. Before, the header was searched for, so a file with text before its OFXv1 header, or with the OFXv2 declaration elsewhere, was accepted. They now raise `OFXHeaderError`. (#279)

### Added

- `OFXTree.parse(encoding=…)` and `parse_header(encoding=…)`: read a file whose body isn't in the encoding its header declares, as a Python codec such as `"cp1252"`. Without it, the body is decoded as the header declares, and a `UnicodeDecodeError` now gives the line and column, and what the header declared. (#284)
- `TreeBuilder(line=…, column=…)`: where the body starts in its file, so that parse errors give positions in the file. `OFXTree.parse()` passes them. (#280)
- `isin2cusip()` and `isin2sedol()`, the inverses of `cusip2isin()` and `sedol2isin()`. They raise `ValueError` for an ISIN from a country whose ISINs don't contain a CUSIP or SEDOL. (#276)
- `CUSIP`, `ISIN` and `SEDOL` objects in `ofxtools.utils`, with `checksum()` and `validate()` methods. Also `validate_sedol()`, to match `validate_cusip()` and `validate_isin()`. (#275)
- A keyword-only `strict` flag on every identifier function and method, which treats lowercase as invalid. (#276)

### Fixed

- `ofxget --write` replaces settings already in `ofxget.cfg` with values that equal the defaults. It used to skip them, so after a bank moved from OFXv1 to OFXv2, `ofxget scan <server> --write` could leave `version = 102`, or write `version = 220` next to an old `unclosedelements = true`, and every later `prof`, `acctinfo` or `stmt` command failed with "OFX version 220 must close all tags". (#281, thanks @conorbronsdon)
- Only whitespace as XML and SGML define it (space, tab, CR and LF) is stripped from around a value. Other Unicode whitespace, such as U+00A0 NO-BREAK SPACE, is kept, as it is data. (#280)
- Character references such as `&#233;` are decoded, including a UTF-16 surrogate pair such as `&#xD83D;&#xDE00;`, which some servers write for a character past U+FFFF; one that isn't to a character, such as `&#0;`, is left as it is. Also, `<TAG/>` is read as an empty element, and text broken up by CDATA or comments is read as one, as XML defines them. (#280)
- The attributes of the OFXv2 `<?OFX …?>` declaration can come in any order, use single quotes, and have spaces around `=`, as XML allows. When the declaration is invalid, the error says how: a missing, unknown, repeated or invalid attribute, or text that can't be read. Each value is checked as before, but in ASCII only: a full-width `２２０` is no longer read as 220. (#279)
- `cusip2isin()` and `sedol2isin()` return an uppercase ISIN for lowercase input, and accept a lowercase `nation`. When an input is invalid, the error says why. (#275)
- `validate_cusip()`, `validate_isin()` and the checksum functions reject non-ASCII digits. For example, a CUSIP with a full-width zero validated as `True`. (#274)
- `settleDate()` doesn't return Columbus Day or Veterans Day: the NYSE is open on those days, but banks are closed, so nothing settles. (#273, thanks @resenorlando)
- `nextBizDay()` and `settleDate()` skip NYSE holidays for `datetime` input, as they did for `date` input. (#270, thanks @wangsingjiesoul)

## [1.5.0](https://github.com/csingley/ofxtools/releases/tag/1.5.0) – 2026-12-27

### Highlights

- **Tax 1099 support is up to date with the OFX Tax Extension 2026.1**, checked against its XML schemas:
  - 13 more forms: 1099-NEC, DA, K, G, A, C, CAP, H, LTC, PATR, Q, S and SA.
  - PDF attachments of forms, and consolidated statement summaries.
  - About 60 elements the existing forms lacked, including TY2026's tips, overtime and Trump account elements.
  - Ask for PDFs with `OFXClient.request_tax1099(..., include_pdf=True)` or `ofxget tax1099 --pdf`.
- **Valid 1099s that failed to parse now parse.** Examples: a 1099-R's gross distribution, more than one distribution code or additional state, and a recipient address without a city.
- **`fi.cfg` is pruned to the 181 entries that can still connect**, from 1,111, and `ofxget list` shows institutions' names again.
- **Python 3.15 is supported.**

### Upgrade notes

- **Some 1099 aggregates are list items now**, as they can repeat:
  - `ADDLSTATETAXWHAGG` on `TAX1099INT_V100`, `TAX1099DIV_V100` and `TAX1099OID_V100`
  - `ORIGSTATE` on `TAX1099DIV_V100`

  Their `addlstatetaxwhagg` and `origstate` attributes are gone. Read them as list items (`for item in form`), and pass them positionally when building a form.
- **Renamed 1099 attributes**, per the spec's tag names. The old names still work, as read-only aliases that raise `DeprecationWarning`:

  | Model | Old name | New name |
  |---|---|---|
  | `TAX1099MISC_V100` | `federaltaxwh` | `fedtaxwh` |
  | `TAX1099R_V100` | `netunapmp` | `netunapemp` |
  | `TAX1099R_V100` | `pertodist` | `pertotdist` |

  `TAX1099R_V100.nonempcomp` is removed; it isn't a 1099-R box.
- **Changed 1099 value types:**
  - `TAX1099MISC_V100.payer5ksales` is a `bool`.
  - `TAX1099R_V100.grossdist` is a `Decimal`, and `taxamtnd` is a `bool`; they were swapped.
  - `FIDIRECTDEPOSITINFO.firoutingnum` is a `str`, so that routing numbers keep their leading zeros.
  - Several codes from one `TAX1099R_V100` are joined in `distcode`, e.g. `"7B"`.
- **More exclusion rules are enforced.** Building a 1099 form that combines elements the schema says are alternatives now raises `OFXSpecError`. For example, `TAX1099MISC_V100` can't have both `sttaxwh` and an `ADDLSTTAXWHAGG`. One rule is relaxed: `PROCDET_V100` no longer needs either `dtaqd` or `dtvar`.
- **There's one `OFXSpecError`.** `ofxtools.Types.OFXSpecError` and `ofxtools.models.base.OFXSpecError` are now the same class, so catching either catches both element and aggregate errors.
- **`fi.cfg` entries removed:** 930 entries that had no URL, a host that no longer exists, a URL that now serves a web page, or a bank that no longer exists. `nevada-old` is now `zions`, as its server is Zions Bank's. If your own `ofxget.cfg` refers to a removed nickname, give it a `url` there.

### What's Changed
* Support Python 3.15, and fix the docs build warnings by @csingley in https://github.com/csingley/ofxtools/pull/260
* Build the docs in CI, failing on any warning by @csingley in https://github.com/csingley/ofxtools/pull/261
* Fix 1099 element names and a type, per the OFX Tax spec by @csingley in https://github.com/csingley/ofxtools/pull/262
* Fix 1099 parse failures on valid OFX, per the OFX Tax schema by @csingley in https://github.com/csingley/ofxtools/pull/263
* Merge the two OFXSpecError classes into one by @csingley in https://github.com/csingley/ofxtools/pull/264
* Prune fi.cfg, and restore the names in `ofxget list` by @csingley in https://github.com/csingley/ofxtools/pull/265
* Bring the 1099 message set up to the OFX Tax Extension 2026.1 by @csingley in https://github.com/csingley/ofxtools/pull/266
* Fix three model bugs: PMTMAILTRNRS, routing numbers, TAGVALUE by @csingley in https://github.com/csingley/ofxtools/pull/267
* Add a tool to audit the tax 1099 models against the OFX Tax schemas by @csingley in https://github.com/csingley/ofxtools/pull/268


**Full Changelog**: https://github.com/csingley/ofxtools/compare/1.4.0...1.5.0

## [1.4.0](https://github.com/csingley/ofxtools/releases/tag/1.4.0) – 2026-12-27

### Upgrade notes

- **Python 3.11 or later is required.** Python 3.10 is no longer supported; pip keeps 3.10 users on 1.3.0.
- **Statement requests need their account fields.** A statement request built without `acctid` or `accttype` now raises `TypeError` when it's constructed, instead of `OFXSpecError` when the request is sent.
- **HTTP errors raise.** With `requests` installed, an FI that answers with an HTTP error status now raises, even if it sends OFX in the body.
- **`OFXTree.convert()` on a tree whose root isn't `<OFX>`** now raises `TypeError` unless you pass the expected class, e.g. `convert(STMTRS)`.
- **`ofxtools.utils.UTC` is now `datetime.timezone.utc`.** Its `repr()` is `datetime.timezone.utc` instead of `<UTC>`, `UTC.dst()` returns `None` instead of `timedelta(0)`, and `utils.UTC is pytz.UTC` is no longer true.
- **Warnings are attributed to the calling code.** A warnings filter that matches `module="ofxtools…"` no longer matches the three warnings this affects; filters by category work as before.
- **Typing:**
  - Models are now declared by annotation, so type checkers check their constructors' arguments: missing or misspelled elements, wrong types, and values outside the allowed choices.
  - Elements with fixed choices are typed as `Literal`s, e.g. `accttype` is `AcctType`, so passing a plain `str` variable is flagged.
  - Models that hold list items, such as `BANKTRANLIST`, check their list items against the item type, but not their keyword arguments.
  - Models declared the old way, by assigning `ofxtools.Types` descriptors, still work.

### What's Changed
* Remove dead checks and import cycles, and type more of ofxtools by @csingley in https://github.com/csingley/ofxtools/pull/239
* Type the Element descriptor and conversion signatures by @csingley in https://github.com/csingley/ofxtools/pull/240
* Type ofxget's settings and scan helpers by @csingley in https://github.com/csingley/ofxtools/pull/241
* Type OFXTree's parse() and convert() by @csingley in https://github.com/csingley/ofxtools/pull/242
* Type the OFX header classes' regex and parse() by @csingley in https://github.com/csingley/ofxtools/pull/243
* Make Element covariant and type Aggregate's field mappings by @csingley in https://github.com/csingley/ofxtools/pull/244
* Type statement request wrapping, and require account fields by @csingley in https://github.com/csingley/ofxtools/pull/245
* Run pyright in CI by @csingley in https://github.com/csingley/ofxtools/pull/246
* Keep the test run out of the user's home directory by @csingley in https://github.com/csingley/ofxtools/pull/247
* Test OFXClient.post_request(), and raise for HTTP errors with requests by @csingley in https://github.com/csingley/ofxtools/pull/248
* Test request_profile()'s profile cache by @csingley in https://github.com/csingley/ofxtools/pull/249
* Test ofxget's config merging and password handling by @csingley in https://github.com/csingley/ofxtools/pull/250
* Drop generated model tests that have nothing to check by @csingley in https://github.com/csingley/ofxtools/pull/251
* Make testToOfx compare the converted aggregate with the spec's OFX by @csingley in https://github.com/csingley/ofxtools/pull/252
* Support Python 3.11 through 3.14, dropping 3.10 by @csingley in https://github.com/csingley/ofxtools/pull/253
* Make utils.UTC datetime.timezone.utc by @csingley in https://github.com/csingley/ofxtools/pull/254
* Chain re-raised exceptions, point warnings at the caller, resolve test FIXMEs by @csingley in https://github.com/csingley/ofxtools/pull/255
* Declare model elements by annotation by @csingley in https://github.com/csingley/ofxtools/pull/256
* Type-check tools/ by @csingley in https://github.com/csingley/ofxtools/pull/257
* Drop the generated signatures of list-holding models by @csingley in https://github.com/csingley/ofxtools/pull/258

**Full Changelog**: https://github.com/csingley/ofxtools/compare/1.3.0...1.4.0

## [1.3.0](https://github.com/csingley/ofxtools/releases/tag/1.3.0) – 2026-12-27

### Upgrade notes

- **Stricter parsing of `CLOSING`:** a `CLOSING` that contains both `CURRENCY` and `ORIGCURRENCY` now raises `OFXSpecError`, as the OFX DTDs require. Investment transactions still accept both.
- **`OFXClient.request_accounts()` now sends the `version` it's given**, and `request_profile()` writes the profile cache only when `persist` is true. Before, both arguments were ignored.
- **Type changes:** `OFXTree.header` is now `OFXHeaderType | None` (it's `None` until `parse()` runs), and statement `trnuid` is now `str | None`. ofxtools now type-checks cleanly under pyright as well as mypy.

### What's Changed
* Write Decimal values in decimal notation, not with an exponent by @gtsmmst in https://github.com/csingley/ofxtools/pull/229
* Keep the sign of UTC offsets between -1 and 0 hours by @mh-masum6875 in https://github.com/csingley/ofxtools/pull/230
* Fix ISIN country codes for Australia, Hungary, Luxembourg, Morocco and Russia by @Talha089 in https://github.com/csingley/ofxtools/pull/231
* Add the remaining ISIN country codes by @Talha089 in https://github.com/csingley/ofxtools/pull/232
* Restrict wheel package discovery to ofxtools by @JaviCKP in https://github.com/csingley/ofxtools/pull/234
* Require setuptools>=77 to build by @csingley in https://github.com/csingley/ofxtools/pull/235
* Test the built wheel in CI by @csingley in https://github.com/csingley/ofxtools/pull/236
* Accept *, @ and # in CUSIP check digits by @eeshsaxena in https://github.com/csingley/ofxtools/pull/233
* Silence the pytest warnings in the test suite by @csingley in https://github.com/csingley/ofxtools/pull/237
* Make ofxtools type-check cleanly under pyright by @csingley in https://github.com/csingley/ofxtools/pull/238

### New Contributors
* @gtsmmst made their first contribution in https://github.com/csingley/ofxtools/pull/229
* @mh-masum6875 made their first contribution in https://github.com/csingley/ofxtools/pull/230
* @Talha089 made their first contribution in https://github.com/csingley/ofxtools/pull/231
* @JaviCKP made their first contribution in https://github.com/csingley/ofxtools/pull/234
* @eeshsaxena made their first contribution in https://github.com/csingley/ofxtools/pull/233

**Full Changelog**: https://github.com/csingley/ofxtools/compare/1.2.1...1.3.0

## [1.2.1](https://github.com/csingley/ofxtools/releases/tag/1.2.1) – 2026-12-23

Thanks to F1Security Team HLML (`@HLMLSAMDO`) for reporting the slow parsing of malformed input fixed in #228.

### What's Changed
* Send ACCTNUM in request_tax1099 by @wavebyrd in https://github.com/csingley/ofxtools/pull/227
* Fix superlinear regex time on malformed headers and unclosed CDATA by @csingley in https://github.com/csingley/ofxtools/pull/228


**Full Changelog**: https://github.com/csingley/ofxtools/compare/1.2.0...1.2.1

## [1.2.0](https://github.com/csingley/ofxtools/releases/tag/1.2.0) – 2026-12-04

### What's Changed
* Stop CDATA values running into the next element by @wavebyrd in https://github.com/csingley/ofxtools/pull/216
* Parse CDATA values that span several lines by @wavebyrd in https://github.com/csingley/ofxtools/pull/217
* Fix off-by-one byte offset in OFXv1 parse_header by @chenyangsu in https://github.com/csingley/ofxtools/pull/218
* Escape element text in tostring_unclosed_elements by @wavebyrd in https://github.com/csingley/ofxtools/pull/219
* Parse empty CDATA sections without swallowing the next element by @dhyabi2 in https://github.com/csingley/ofxtools/pull/220
* Accept a UTF-8 byte order mark before the OFXv2 XML declaration by @kevincommits in https://github.com/csingley/ofxtools/pull/221
* Add end-to-end OFXTree.parse() test for OFXv1 header without trailing newline by @chenyangsu in https://github.com/csingley/ofxtools/pull/222
* Fix non-ASCII OFXv1 header read and Aggregate deepcopy/pickle recursion by @csingley in https://github.com/csingley/ofxtools/pull/223
* Add static types to models: typed descriptors, list items and shortcuts by @csingley in https://github.com/csingley/ofxtools/pull/224

### New Contributors
* @chenyangsu made their first contribution in https://github.com/csingley/ofxtools/pull/218
* @dhyabi2 made their first contribution in https://github.com/csingley/ofxtools/pull/220
* @kevincommits made their first contribution in https://github.com/csingley/ofxtools/pull/221
* @csingley made their first contribution in https://github.com/csingley/ofxtools/pull/223

**Full Changelog**: https://github.com/csingley/ofxtools/compare/1.1.2...1.2.0

## [1.1.2](https://github.com/csingley/ofxtools/releases/tag/1.1.2) – 2026-11-22

Patch release fixing `BANKMSGSRQV1.statements`, which silently dropped `STMTENDRQ` entries.

The property tested `isinstance(trnrq, STMTTRNRQ)` twice, so the `STMTENDTRNRQ` branch never ran. Present since 0.8.21. Fixed in #215 (thanks @wavebyrd).

## [1.1.1](https://github.com/csingley/ofxtools/releases/tag/1.1.1) – 2026-06-12

Patch release fixing `ofxget` import error on Python 3.10–3.12.

The 1.1.0 release shipped with `argparse._SubParsersAction[Any]` as a runtime annotation in `ofxget.py`, which raises `TypeError` on Python 3.10–3.12 where that private type is not subscriptable. This release fixes the issue by adding `from __future__ import annotations` to all library modules, deferring annotation evaluation uniformly across the codebase.

## [1.1.0](https://github.com/csingley/ofxtools/releases/tag/1.1.0) – 2026-06-12

### Type annotations
The library now passes `mypy --strict` across all 49 source files. Remaining
`type: ignore` suppressions are confined to genuine architectural boundaries
(dynamic metaclass-driven model classes, mixin attribute access) and are each
tagged with a specific error code. `strict = true` is enforced in CI so this
won't regress.

### Code quality
- `Aggregate._convert()` refactored from `functools.reduce()` to a plain `for`
  loop — same logic, substantially easier to read. Also fixed a latent variable
  shadowing bug where the loop variable `elem` masked the outer parameter.
- `make_header()` in `header.py` now uses `cast()` instead of `type: ignore`
  to handle the dict-dispatch return type, making intent explicit.

### Documentation
- Full docs polish: README, installation, parser, client, generating, sqlalchemy,
  contributing, and resources pages reviewed and updated.
- Switched to Read the Docs theme (`sphinx_rtd_theme`).
- Fixed broken SQLAlchemy 2.0 code examples in `sqlalchemy.rst`.
- Improved docstrings on `Aggregate` and `OFXClient`.

### Project hygiene
- Added `CONTRIBUTING.md` at repo root (GitHub surfaces this on the contribute flow).
- Added `SECURITY.md` with vulnerability reporting guidance.
- Added GitHub repo topics: `ofx`, `finance`, `python`, `banking`, `open-banking`.
- Added `Documentation`, `Source`, and `Bug Tracker` URLs to `pyproject.toml`.
- Added header comment to `fi.cfg` noting its community-maintained status.
- CI now enforces `mypy --strict` (library code only), `ruff check`, and `ruff format`.

## [1.0.1](https://github.com/csingley/ofxtools/releases/tag/1.0.1) – 2026-06-12

A cleanup release, after the code was brought up to date with current Python.

_These notes were rebuilt from the git history, when the changelog was added; the release's original notes were a copy of 1.1.0's._

- **NYSE calendar, Easter and settlement-date utilities** in `ofxtools.utils` (`NYSEcalendar`, `findEaster()`, `nextBizDay()`, `settleDate()`) are enabled again. Their holiday rules are fixed: Thanksgiving is the fourth Thursday; Independence Day and Christmas on a weekend are observed on the nearest weekday; and New Year's Day on a Sunday is observed on the Monday.
- **Fixed:** `TAX1099MISC_V100` never ran its validation, as it checked uppercase argument names. Also fixed: three bugs in `ofxget`.
- **Errors:** library code raises exceptions instead of using `assert`.
- **Docs:** inaccuracies and defunct references are fixed, and there's a page on the utilities.

## [1.0.0](https://github.com/csingley/ofxtools/releases/tag/v1.0.0) – 2026-06-11

### What's Changed
* Bring Python current in GHA by @gliptak in https://github.com/csingley/ofxtools/pull/169
* Correct black formatting by @gliptak in https://github.com/csingley/ofxtools/pull/170
* Run nose2 in GHA by @gliptak in https://github.com/csingley/ofxtools/pull/171
* Test with pytest by @gliptak in https://github.com/csingley/ofxtools/pull/173
* Catch ofxget scan exceptions, allow V1 headers to support later versions by @plummer86 in https://github.com/csingley/ofxtools/pull/181
* Change acctid type to NagString by @diraol in https://github.com/csingley/ofxtools/pull/183
* https://github.com/csingley/ofxtools/issues/70 by @hleofxquotes in https://github.com/csingley/ofxtools/pull/74
* one of my banks does not send a COMPRESSION in V1 header by @reedstrm in https://github.com/csingley/ofxtools/pull/192
* Bump actions/checkout from 4 to 6 by @dependabot[bot] in https://github.com/csingley/ofxtools/pull/203
* Bump actions/setup-python from 5 to 6 by @dependabot[bot] in https://github.com/csingley/ofxtools/pull/204

### New Contributors
* @gliptak made their first contribution in https://github.com/csingley/ofxtools/pull/169
* @plummer86 made their first contribution in https://github.com/csingley/ofxtools/pull/181
* @diraol made their first contribution in https://github.com/csingley/ofxtools/pull/183
* @hleofxquotes made their first contribution in https://github.com/csingley/ofxtools/pull/74
* @reedstrm made their first contribution in https://github.com/csingley/ofxtools/pull/192
* @dependabot[bot] made their first contribution in https://github.com/csingley/ofxtools/pull/203

**Full Changelog**: https://github.com/csingley/ofxtools/compare/0.9.5...v1.0.0

## Earlier releases

Releases before 1.0.0 have no release notes on GitHub. See the [git history](https://github.com/csingley/ofxtools/commits/master).
