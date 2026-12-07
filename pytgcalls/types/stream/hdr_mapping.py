from enum import Enum

from ntgcalls import HdrMapping as RawHdrMapping

from ..py_object import PyObject


class HdrMapping(PyObject, Enum):
    AUTO = RawHdrMapping.AUTO
    CPU = RawHdrMapping.CPU
    OFF = RawHdrMapping.OFF
