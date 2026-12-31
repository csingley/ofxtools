.. _contributing:

Contributing to ``ofxtools``
============================
To start hacking on the source, see the section entitled "Developer's
installation" under :ref:`installation`.

Make sure your changes haven't broken anything by running the tests:

.. code:: bash

    pytest --cov=ofxtools tests/

To view a report of which parts of the code aren't covered by tests:

.. code:: bash

    coverage report -m

Also run the linter and type checkers before submitting:

.. code:: bash

    ruff check ofxtools/ tests/
    mypy
    pyright ofxtools/ tests/typing/ tools/

If users would notice your change, add an entry for it under "Unreleased" in
``CHANGELOG.md``: in "Upgrade notes" if it could break their code, otherwise in
"Added" or "Fixed".  Write it for users, saying what changed for them, and give
the pull request's number.

Feel free to `create pull requests`_ on `ofxtools repository on GitHub`_.

Test coverage for new code is strongly encouraged.


Using AI coding assistants
==========================
AI coding assistants are welcome.  What matters is that a person stands behind
each pull request:

* **Understand the change.**  You should be able to explain in your own words
  what it does, why it's right, and what else it affects.  If you couldn't
  discuss it in review without asking the assistant, it isn't ready.
* **Read everything before you post it**, including the description and
  comments as GitHub renders them, not just the code.  Run the checks above
  yourself.
* **Talk to the maintainer yourself.**  Don't pass review comments to an agent
  and post its replies.  Questions about the domain, such as the OFX spec,
  SGML, XML or character encodings, are welcome: bring what you've learned and
  what you're unsure of.
* **Say in the description that you used one**, briefly.

Instructions for the agents themselves are in ``AGENTS.md``.


Releasing
=========
Releases are published to PyPI by the ``Publish to PyPI`` GitHub Actions
workflow (``.github/workflows/publish.yml``).  The workflow runs when a
GitHub release is *published*; pushing a tag by itself does not trigger it.

1. Update ``version`` in ``pyproject.toml``.  In ``CHANGELOG.md``, rename
   "Unreleased" to the version and date, as the earlier releases are, and
   start a new, empty "Unreleased" section above it.  Commit both.
2. Push to ``master`` and wait for the ``CI tests`` workflow to pass.
3. Tag the release (tags have no ``v`` prefix) and push the tag:

   .. code:: bash

       git tag -a X.Y.Z -m "X.Y.Z"
       git push origin X.Y.Z

4. Publish a GitHub release for that tag:

   .. code:: bash

       python tools/release_notes.py X.Y.Z > notes.md
       gh release create X.Y.Z --title X.Y.Z --notes-file notes.md --generate-notes

   The release notes are the version's section of ``CHANGELOG.md``, followed
   by the list of pull requests GitHub generates.  Publishing the release
   builds the package and uploads it to PyPI via trusted publishing.
5. Check that the ``Publish to PyPI`` run succeeded and that the new version
   appears at https://pypi.org/project/ofxtools/.


Adding New OFX Messages
=======================
As an example, I'll document the implementation of bank fund transfers.

Download a copy of the `OFXv2.03`_ spec.  The messages we want to implement
are located in Section 11.7.  Since these messages appear in the hierarchy
under ``BANKMSGSETV1``, we'll put them under ``ofxtools.models.bank``.

Request and Response
--------------------
In order to implement ``INTRARQ`` (the command clients use to request
a funds transfer) we'll first need to define any aggregates it refers to -
in this case, ``XFERINFO``.

.. image:: xferinfo.png

Here's how we translate the spec into Python.

.. code:: python

    import datetime
    import decimal
    from typing import final

    from ofxtools.models.bank.stmt import (
        BANKACCTFROM, BANKACCTTO, CCACCTFROM, CCACCTTO,
    )
    from ofxtools.models.base import Aggregate, typed_init

    @final
    @typed_init
    class XFERINFO(Aggregate):
        """OFX section 11.3.5"""

        bankacctfrom: BANKACCTFROM | None = None
        ccacctfrom: CCACCTFROM | None = None
        bankacctto: BANKACCTTO | None = None
        ccacctto: CCACCTTO | None = None
        trnamt: decimal.Decimal
        dtdue: datetime.datetime | None = None

        requiredMutexes = [
            ["bankacctfrom", "ccacctfrom"],
            ["bankacctto", "ccacctto"],
        ]

We create a subclass of ``ofxtools.models.base.Aggregate``, where the class
name is the OFX tag in ALL CAPS.  We annotate a class attribute for each tag
that can appear under ``XFERINFO``, in the order the spec gives them - the
attribute names must be all lowercase.

Container aggregates are annotated with the relevant model class.

Data-bearing elements are annotated with the Python type of their values -
``decimal.Decimal`` for ``TRNAMT`` and ``datetime.datetime`` for ``DTDUE``, as
indicated by the spec.  The spec prints ``TRNAMT`` in **bold**, which means it
is required.  An element is required unless its type includes ``None``; an
optional element must be set to ``None``, which is its default.

When the class is created, ``Aggregate`` turns each annotation into a validator
from ``ofxtools.Types`` (``Decimal(required=True)`` for ``trnamt``, and so on),
which converts and validates values as they're set.  The ``typed_init``
decorator tells type checkers that the constructor takes each element as a
keyword argument of its annotated type, so that e.g. a missing ``trnamt`` or
a misspelled argument is caught before the code runs.

The spec also states that either ``BANKACCTFROM`` or ``CCACCTFROM`` must
appear in ``XFERINFO``, as well as either ``BANKACCTTO`` or ``CCACCTTO``.
We can't simply make the relevant elements required - that would require all
of them to appear in any valid ``XFERINFO`` instance, which is clearly not
right.  Instead of attribute-level validation, these kinds of class-level
constraints are enforced by separate class attributes.

In this case, we employ the awkwardly-named
``ofxtools.models.base.Aggregate.requiredMutexes``, which requires that
exactly one of each sequence of attribute names must be passed to
``Aggregate.__init__()``.  Note the lower-case naming.

Occasionally the spec gives one tag different structures under different
parents.  For example, the OFX Tax Extension's ``PAYERADDR`` lists the payer's
name first in most forms, but last in ``TAX1099G_V100`` and a few others.
Since the class name is the tag, the second structure needs a class of its own
under another name, which declares the tag it really has:

.. code:: python

    @final
    @typed_init
    class PAYERADDRESSTYPE(Aggregate):
        """Payer name and address, name last"""

        ofxtag: ClassVar[str] = "PAYERADDR"
        ...

The parent annotates its attribute with that class
(``payeraddr: PAYERADDRESSTYPE | None = None``), and ``Aggregate`` parses the
child with the class its parent declares.  A tag on its own still means the
class named for it.

With ``XFERINFO`` in hand, defining the request aggregate (``INTRARQ``) is simple.

.. image:: intrarq.png

.. code:: python

    @final
    @typed_init
    class INTRARQ(Aggregate):
        """OFX section 11.7.1.1"""

        xferinfo: XFERINFO

Now we move on to the corresponding server response aggregate (``INTRARS``).
``INTRARS`` contains a new subaggregate (``XFERPRCSTS``) for the server
to indicate transfer status; we'll need to implement that first so that
``INTRARS`` can refer to it.  Here's the spec.

.. image:: xferprcsts.png

The ``XFERPRCCODE`` element only allows specifically enumerated values, which
we annotate as a ``typing.Literal``.  Type checkers then know the values
allowed, and ``Aggregate`` validates them at runtime.

.. code:: python

    from typing import Literal

    @final
    @typed_init
    class XFERPRCSTS(Aggregate):
        """OFX section 11.3.6"""

        xferprccode: Literal[
            "WILLPROCESSON", "POSTEDON", "NOFUNDSON", "CANCELEDON", "FAILEDON"
        ]
        dtxferprc: datetime.datetime

Having ``XFERPRCSTS``, we can define the response aggregate.

.. image:: intrars.png


This features a new kind of constraint.  While ``DTXFERPRJ`` and ``DTPOSTED``
are mutually exclusive, the absence of boldface type indicates that it's valid
to omit them both, which means we can't use ``Aggregate.requiredMutexes`` as
we did for ``XFERINFO`` above.

Instead we express this class-level constraint via ``Aggregate.optionalMutexes``,
again using lower-case attribute names within.

.. code:: python

    from typing import Annotated

    from ofxtools.models.i18n import CurrencyCode
    from ofxtools.Types import Length

    @final
    @typed_init
    class INTRARS(Aggregate):
        """OFX section 11.7.1.2"""

        curdef: CurrencyCode
        srvrtid: Annotated[str, Length(10)]
        xferinfo: XFERINFO
        dtxferprj: datetime.datetime | None = None
        dtposted: datetime.datetime | None = None
        recsrvrtid: Annotated[str | None, Length(10)] = None
        xferprcsts: XFERPRCSTS | None = None

        optionalMutexes = [
            ["dtxferprj", "dtposted"],
        ]

The definition of *currsymbol* type refers to the three-letter currency codes
in ISO-4217.  Happily we've already defined them in ``ofxtools.models.i18n``,
along with ``CurrencyCode``, which annotates an element whose value is one of
them.  There are too many codes for a ``Literal`` to be useful, so
``CurrencyCode`` is ``Annotated[str, OneOf(*CURRENCY_CODES)]``: an
``ofxtools.Types`` validator in the ``Annotated`` metadata is used as is.

Also note ``ofxtools.Types.Length``, which limits the length of a string.
Pass ``strict=False`` for elements that FIs commonly send too long: they
then only warn.  Similarly, ``ofxtools.Types.Scale`` rounds a
``decimal.Decimal`` to a number of decimal places.

In addition to creating account transfers with ``INTRARQ``, there are also
messages for clients to modify or cancel existing transfer requests:

.. image:: intramodrq.png

.. code:: python

    @final
    @typed_init
    class INTRAMODRQ(Aggregate):
        """OFX section 11.7.2.1"""

        srvrtid: Annotated[str, Length(10)]
        xferinfo: XFERINFO

.. image:: intramodrs.png

.. code:: python

    @final
    @typed_init
    class INTRAMODRS(Aggregate):
        """OFX section 11.7.2.2"""

        srvrtid: Annotated[str, Length(10)]
        xferinfo: XFERINFO
        xferprcsts: XFERPRCSTS | None = None

.. image:: intracanrq.png

.. code:: python

    @final
    @typed_init
    class INTRACANRQ(Aggregate):
        """OFX section 11.7.3.1"""

        srvrtid: Annotated[str, Length(10)]

.. image:: intracanrs.png

.. code:: python

    @final
    @typed_init
    class INTRACANRS(Aggregate):
        """OFX section 11.7.3.2"""

        srvrtid: Annotated[str, Length(10)]

Those are all the basic funds transfer commands, but we're not quite done yet.
Every request or response in OFX is transmitted in a transaction wrapper bearing a
unique identifier, The structure of these wrappers is laid out in Section
2.4.6.1 of the OFX spec.

.. image:: trnrq_trnrs.png

This commonly-repeated pattern is factored out in
``ofxtools.models.wrapperbases`` as base classes for the various
``*TRNRQ`` / ``*TRNRS`` classes to inherit.

.. code:: python

    from ofxtools.models.common import OFXEXTENSION, STATUS

    @typed_init
    class TrnRq(Aggregate):
        trnuid: Annotated[str, Length(36)]
        cltcookie: Annotated[str | None, Length(32)] = None
        tan: Annotated[str | None, Length(80)] = None
        ofxextension: OFXEXTENSION | None = None


    @typed_init
    class TrnRs(Aggregate):
        trnuid: Annotated[str, Length(36)]
        status: STATUS
        cltcookie: Annotated[str | None, Length(32)] = None
        ofxextension: OFXEXTENSION | None = None

Using these base classes, we just need to add attributes for each type of
request/response they can wrap, along with class-level constraints enforcing
the choice of a single wrapped entity.  A subclass of a class decorated with
``typed_init`` must be decorated too, for type checkers to know of its own
elements.

Note that ``*TRNRQ`` wrappers **must** contain a request, while the spec
allows empty ``*TRNRS`` wrappers, so we set ``requiredMutexes`` and
``optionalMutexes`` respectively.

.. code:: python

    from ofxtools.models.wrapperbases import TrnRq, TrnRs

    @final
    @typed_init
    class INTRATRNRQ(TrnRq):
        """OFX section 11.7.1.1"""

        intrarq: INTRARQ | None = None
        intramodrq: INTRAMODRQ | None = None
        intracanrq: INTRACANRQ | None = None

        requiredMutexes = [
            ["intrarq", "intramodrq", "intracanrq"],
        ]


    @final
    @typed_init
    class INTRATRNRS(TrnRs):
        """OFX section 11.7.1.2"""

        intrars: INTRARS | None = None
        intramodrs: INTRAMODRS | None = None
        intracanrs: INTRACANRS | None = None

        optionalMutexes = [
            ["intrars", "intramodrs", "intracanrs"],
        ]

Recurring Requests
------------------
In addition to one-time fund transfer requests, a bit further down the spec
also details messages for creating, modifying, and canceling recurring funds
transfers.  This just repeats the pattern of ``INTRARQ`` and ``INTRARS``.

.. image:: recintrarq.png

.. code:: python

    from ofxtools.models.bank.recur import RECURRINST

    @final
    @typed_init
    class RECINTRARQ(Aggregate):
        """OFX section 11.10.1.1"""

        recurrinst: RECURRINST
        intrarq: INTRARQ

.. image:: recintrars.png

.. code:: python

    @final
    @typed_init
    class RECINTRARS(Aggregate):
        """OFX section 11.10.1.2"""

        recsrvrtid: Annotated[str, Length(10)]
        recurrinst: RECURRINST
        intrars: INTRARS

.. image:: recintramodrq.png

.. code:: python

    @final
    @typed_init
    class RECINTRAMODRQ(Aggregate):
        """OFX section 11.10.2.1"""

        recsrvrtid: Annotated[str, Length(10)]
        recurrinst: RECURRINST
        intrarq: INTRARQ
        modpending: bool

.. image:: recintramodrs.png

.. code:: python

    @final
    @typed_init
    class RECINTRAMODRS(Aggregate):
        """OFX section 11.10.2.2"""

        recsrvrtid: Annotated[str, Length(10)]
        recurrinst: RECURRINST
        intrars: INTRARS
        modpending: bool

.. image:: recintracanrq.png

.. code:: python

    @final
    @typed_init
    class RECINTRACANRQ(Aggregate):
        """OFX section 11.10.3.1"""

        recsrvrtid: Annotated[str, Length(10)]
        canpending: bool

.. image:: recintracanrs.png

.. code:: python

    @final
    @typed_init
    class RECINTRACANRS(Aggregate):
        """OFX section 11.10.3.2"""

        recsrvrtid: Annotated[str, Length(10)]
        canpending: bool

.. code:: python

    @final
    @typed_init
    class RECINTRATRNRQ(TrnRq):
        """OFX section 11.10.1.1"""

        recintrarq: RECINTRARQ | None = None
        recintramodrq: RECINTRAMODRQ | None = None
        recintracanrq: RECINTRACANRQ | None = None

        requiredMutexes = [
            ["recintrarq", "recintramodrq", "recintracanrq"],
        ]

.. code:: python

    @final
    @typed_init
    class RECINTRATRNRS(TrnRs):
        """OFX section 11.10.1.2"""

        recintrars: RECINTRARS | None = None
        recintramodrs: RECINTRAMODRS | None = None
        recintracanrs: RECINTRACANRS | None = None

        optionalMutexes = [
            ["recintrars", "recintramodrs", "recintracanrs"],
        ]


Synchronization
---------------
Besides commands to perform funds transfers, the OFX spec also defines messages
for downloading funds transfer activity.  The synchronization protocol and
its messages are detailed in a different chapter of the spec - Section 11.12.2.

.. image:: intrasyncrq.png


.. image:: intrasyncrs.png

The requirement that each ``*SYNCRQ`` / ``*SYNCRS`` may contain a variable
number of transaction wrappers means that we can't annotate these wrappers as
single elements, each of which is a single instance attribute.

Contained aggregates that are allowed to appear more than once are instead
defined with a validator of type ``ofxtools.Types.ListAggregate``, annotated as
a ``ClassVar``, and accessed via the Python list API.  Unique children are
annotated in the usual manner, and accessed as instance attributes.

The base class's type parameter (e.g. ``SyncRqList[INTRATRNRQ]``) is the type
of the list items.  The constructor takes the list items as positional
arguments, e.g. ``INTRASYNCRQ(intratrnrq0, intratrnrq1, token="1",
rejectifmissing=False, bankacctfrom=acct)``.  ``typed_init`` can't express
those, so a model holding list items isn't decorated with it, and nor is a
base class of one (here ``SyncRqList`` and ``SyncRsList``).  Type checkers
check its list items against the type parameter, but not its keyword
arguments.

The token elements shared by all ``*SYNCRQ`` / ``*SYNCRS`` are factored out
in ``ofxtools.models.wrapperbases`` as ``SyncRqList`` and ``SyncRsList``.
Here's how it looks in ``ofxtools.models.bank.sync``.

.. code:: python

    from typing import ClassVar

    from ofxtools.models.wrapperbases import SyncRqList, SyncRsList
    from ofxtools.Types import ListAggregate

    @final
    class INTRASYNCRQ(SyncRqList[INTRATRNRQ]):
        """OFX section 11.12.2.1"""

        bankacctfrom: BANKACCTFROM | None = None
        ccacctfrom: CCACCTFROM | None = None
        intratrnrq: ClassVar = ListAggregate(INTRATRNRQ)

        requiredMutexes = [
            *SyncRqList.requiredMutexes,
            ["bankacctfrom", "ccacctfrom"],
        ]


    @final
    class INTRASYNCRS(SyncRsList[INTRATRNRS]):
        """OFX section 11.12.2.2"""

        bankacctfrom: BANKACCTFROM | None = None
        ccacctfrom: CCACCTFROM | None = None
        intratrnrs: ClassVar = ListAggregate(INTRATRNRS)

        requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


    @final
    class RECINTRASYNCRQ(SyncRqList[RECINTRATRNRQ]):
        """OFX section 11.12.5.1"""

        bankacctfrom: BANKACCTFROM | None = None
        ccacctfrom: CCACCTFROM | None = None
        recintratrnrq: ClassVar = ListAggregate(RECINTRATRNRQ)

        requiredMutexes = [
            *SyncRqList.requiredMutexes,
            ["bankacctfrom", "ccacctfrom"],
        ]


    @final
    class RECINTRASYNCRS(SyncRsList[RECINTRATRNRS]):
        """OFX section 11.12.5.2"""

        bankacctfrom: BANKACCTFROM | None = None
        ccacctfrom: CCACCTFROM | None = None
        recintratrnrs: ClassVar = ListAggregate(RECINTRATRNRS)

        requiredMutexes = [["bankacctfrom", "ccacctfrom"]]

Extending the Message Set
-------------------------
We have defined the funds transfer service, but we still need to add it to
the banking message set (the top-level wrappers).  We need to edit the
relevant classes in ``ofxtools.models.bank.msgsets``.

.. code:: python

    @final
    class BANKMSGSRQV1(Aggregate[...]):
        """OFX section 11.13.1.1.1"""

        ...
        intratrnrq: ClassVar = ListAggregate(INTRATRNRQ)
        recintratrnrq: ClassVar = ListAggregate(RECINTRATRNRQ)
        intrasyncrq: ClassVar = ListAggregate(INTRASYNCRQ)
        recintrasyncrq: ClassVar = ListAggregate(RECINTRASYNCRQ)
        ...


    @final
    class BANKMSGSRSV1(Aggregate[...]):
        """OFX section 11.13.1.1.2"""

        ...
        intratrnrs: ClassVar = ListAggregate(INTRATRNRS)
        recintratrnrs: ClassVar = ListAggregate(RECINTRATRNRS)
        intrasyncrs: ClassVar = ListAggregate(INTRASYNCRS)
        recintrasyncrs: ClassVar = ListAggregate(RECINTRASYNCRS)
        ...

Add the new list items' types to each base class's type parameter too.

Then we need to define the funds transfer profile.

.. image:: intrasyncrs.png

``PROCDAYSOFF`` may appear any number of times, so ``XFERPROF`` is an
``ElementList``, which holds the values of a repeated
element (rather than aggregates) as its list items.  These are declared with a validator of type
``ofxtools.Types.ListElement``, which wraps the validator of each value.

.. code:: python

    from ofxtools.models.bank.msgsets import DAYS
    from ofxtools.models.base import ElementList
    from ofxtools.Types import ListElement, OneOf

    @final
    class XFERPROF(ElementList[str]):
        """OFX section 11.13.2.2"""

        procdaysoff: ClassVar = ListElement(OneOf(*DAYS))
        procendtm: datetime.time
        cansched: bool
        canrecur: bool
        canmodxfer: bool
        canmodmdls: bool
        modelwnd: Annotated[int, Length(3)]
        dayswith: Annotated[int, Length(3)]
        dfltdaystopay: Annotated[int, Length(3)]

Finally, we add the funds transfer profile to the message set.

.. code:: python

    @final
    class BANKMSGSETV1(ElementList[str]):
        """OFX section 11.13.2.1"""

        ...
        xferprof: XFERPROF | None = None
        ...

All done!


Updating to a new OFX Tax Extension
===================================
FDX publishes a new version of the `OFX Tax Extension`_ most years, with
XML schemas (``*.xsd``) alongside the PDF spec.  ``tools/audit_tax_schema.py``
compares ``ofxtools.models.tax1099`` with them.  Download and unzip the
schemas, then point the script at the folder holding them:

.. code:: bash

    python tools/audit_tax_schema.py ~/Downloads/OFXTax.v2026.1

It walks the 1099 message set down from ``TAX1099RQ``, ``TAX1099RS`` and
``TAX1099MSGSETV1``, comparing each model class with the schema type its
parent uses there, and lists:

* elements missing from the models (``*`` marks required ones), and elements
  the schemas no longer have;
* elements out of order, or repeating in one but not the other;
* value types that differ;
* where a model is stricter than the schema, which makes ofxtools reject
  valid data: an element the model requires but the schema doesn't, or a
  shorter maximum length;
* schema choices that no ``optionalMutexes``/``requiredMutexes`` group covers.

It exits with status 1 if it lists anything.  Differences ofxtools keeps on
purpose are in the script's ``ACCEPTED``, which it lists separately.

Keep an element the schema has dropped, as optional, so that files for earlier
tax years still parse.  The PDF spec says when an element was added or
dropped (e.g. "New for TY2026"), which the schemas don't.

For a new form, ``--skeleton`` prints a draft model class for a schema type,
to finish by hand - the ``TODO`` comments at its end flag what it can't
express, such as choices and repeated elements:

.. code:: bash

    python tools/audit_tax_schema.py ~/Downloads/OFXTax.v2026.1 --skeleton Tax1099NEC_V100

Add its sample to ``tests/test_spec_tax1099_2026.py`` too.


.. _OFX Tax Extension: https://financialdataexchange.org/about-fdx/ofx-work-group/
.. _create pull requests: https://help.github.com/articles/using-pull-requests/
.. _ofxtools repository on GitHub: https://github.com/csingley/ofxtools
.. _OFXv2.03: https://financialdataexchange.org/ofx
