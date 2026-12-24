# SPDX-License-Identifier: MIT
"""The mutants tools/mutation_check.py runs, one module per part of the roadmap,
in roadmap order. Each is (label, file, exact text, replacement, test arguments,
regenerate headers first, build whose exe the tests read or None).

A new rule's mutant goes into its part's module (or a new module, listed here).
"""

from .core import MUTANTS as _core
from .lua import MUTANTS as _lua
from .arguments import MUTANTS as _arguments
from .returns import MUTANTS as _returns
from .signatures import MUTANTS as _signatures
from .tables import MUTANTS as _tables
from .limits14 import MUTANTS as _limits14
from .bases import MUTANTS as _bases
from .both_sides import MUTANTS as _both_sides
from .limits import MUTANTS as _limits
from .second import MUTANTS as _second
from .names import MUTANTS as _names
from .naming import MUTANTS as _naming
from .functions import MUTANTS as _functions
from .addresses import MUTANTS as _addresses
from .registration import MUTANTS as _registration
from .pointees import MUTANTS as _pointees
from .fills import MUTANTS as _fills
from .registers import MUTANTS as _registers
from .propnames import MUTANTS as _propnames
from .slotparams import MUTANTS as _slotparams
from .slotproof import MUTANTS as _slotproof
from .accessors import MUTANTS as _accessors
from .diagnostics import MUTANTS as _diagnostics
from .insns import MUTANTS as _insns
from .imports import MUTANTS as _imports
from .objwalk import MUTANTS as _objwalk
from .fields import MUTANTS as _fields
from .pointed import MUTANTS as _pointed
from .schemas import MUTANTS as _schemas
from .setnames import MUTANTS as _setnames
from .database import MUTANTS as _database
from .example import MUTANTS as _example
from .saved import MUTANTS as _saved
from .savedwork import MUTANTS as _savedwork
from .inplace import MUTANTS as _inplace
from .telemetry import MUTANTS as _telemetry
from .savedptrs import MUTANTS as _savedptrs
from .references import MUTANTS as _references
from .arrays import MUTANTS as _arrays
from .growing import MUTANTS as _growing
from .lists import MUTANTS as _lists
from .births import MUTANTS as _births
from .picks import MUTANTS as _picks
from .rooms import MUTANTS as _rooms
from .engine import MUTANTS as _engine
from .enginedoc import MUTANTS as _enginedoc
from .passing import MUTANTS as _passing
from .made import MUTANTS as _made
from .said import MUTANTS as _said
from .categories import MUTANTS as _categories
from .gamelua import MUTANTS as _gamelua
from .bridge import MUTANTS as _bridge

MUTANTS = (_core + _lua + _arguments + _returns + _signatures + _tables + _limits14 + _bases + _both_sides
           + _limits + _second + _names + _naming + _functions + _addresses + _registration + _pointees + _fills + _registers
           + _propnames + _slotparams + _slotproof
           + _accessors + _diagnostics + _insns + _imports + _objwalk + _fields + _pointed + _schemas + _setnames + _database + _example
           + _saved + _savedwork + _picks + _inplace + _telemetry + _rooms + _savedptrs + _references + _arrays
           + _growing + _lists + _births + _engine + _enginedoc + _passing + _made + _said + _categories
           + _gamelua + _bridge)
