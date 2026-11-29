# SPDX-License-Identifier: Apache-2.0
"""Produce the lab's stand-alone, unsigned shadPS4 ELF CPU probe."""
from struct import pack

ELF_HEADER = '<16sHHIQQQIHHHHHH'
PROGRAM_HEADER = '<IIQQQQQQ'
LOAD = 1
DYNAMIC = 2
PROCESS_PARAMETERS = 0x61000001
ELF_DYNEXEC = 0xfe10


def build_probe():
    # The program calculates 7 * 6 and calls the emulator-supplied exit
    # callback only if the result is 42. Then it waits for the host to stop it.
    code = bytes.fromhex(
        'b8 07 00 00 00 6b c0 06 83 f8 2a 75 0a'
        '48 83 ec 08 ff d6 48 83 c4 08 f3 90 eb fc'
    )
    parameters = pack('<QIIQ', 24, 0x4942524f, 1, 0x05000000)
    dynamic = bytes(16)  # DT_NULL, with no imported modules or relocations.
    code_address, parameter_address, dynamic_address = 0x100, 0x120, 0x140
    size = dynamic_address + len(dynamic)
    header = pack(ELF_HEADER, b'\x7fELF\x02\x01\x01\x09' + bytes(8),
                  ELF_DYNEXEC, 62, 1, code_address, 64, 0, 0, 64, 56, 3, 0, 0, 0)

    def segment(kind, access, start, length, alignment):
        return pack(PROGRAM_HEADER, kind, access, start, start, start, length, length, alignment)

    program = bytearray(size)
    headers = header + segment(LOAD, 5, 0, size, 0x4000)
    headers += segment(PROCESS_PARAMETERS, 4, parameter_address, len(parameters), 8)
    headers += segment(DYNAMIC, 4, dynamic_address, len(dynamic), 8)
    program[:len(headers)] = headers
    program[code_address:code_address + len(code)] = code
    program[parameter_address:parameter_address + len(parameters)] = parameters
    program[dynamic_address:] = dynamic
    return bytes(program)
