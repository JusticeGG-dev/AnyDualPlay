# SPDX-License-Identifier: Apache-2.0
"""Generate the project's own 32 KiB Game Boy input, image and tone program."""


def build_rom(variant):
    if type(variant) is not int or variant not in (0, 1):
        raise ValueError('only the two owned probe variants are implemented')
    frequency_register = (1750, 1920)[variant]
    initial_palette = (0x00, 0xff)[variant]
    rom = bytearray(32768)
    # Entry point skips the cartridge header. The emulators run without a boot ROM.
    rom[0x100:0x104] = bytes.fromhex('00 c3 50 01')
    # Match the four-byte format signature used in mGBA's GBSynthesizeROM.
    # The rest of the logo field is empty and the probe uses no boot firmware.
    rom[0x104:0x108] = bytes.fromhex('ce ed 66 66')
    rom[0x134:0x140] = b'ADP ROUTE ' + bytes((ord('0') + variant, 0))
    rom[0x14d] = (-sum(rom[0x134:0x14d]) - 25) & 0xff
    program = bytes.fromhex(
        'f3'                    # DI
        'f0 40 cb 7f 28 06'      # Skip vblank wait if LCD is already disabled.
        'f0 44 fe 90 38 fa'      # Wait until LY reaches the vertical blank.
        'af e0 40'              # Disable LCD before touching VRAM.
        '21 00 80 01 00 20'      # HL=VRAM, BC=8192 bytes.
        'af 22 0b 78 b1 20 f9'   # Clear VRAM and tile maps.
        '3e 80 e0 26'           # Enable sound.
        '3e 77 e0 24'           # Channel mixer volume.
        '3e 22 e0 25'           # Route pulse channel 2 to both outputs.
        '3e 80 e0 16'           # Pulse duty cycle.
        '3e f0 e0 17'           # Fixed envelope.
    ) + bytes((0x3e, frequency_register & 0xff, 0xe0, 0x18,
               0x3e, 0x80 | (frequency_register >> 8), 0xe0, 0x19,
               0x06, initial_palette))
    program += bytes.fromhex(
        '78 e0 47'              # Write initial monochrome palette.
        '3e 91 e0 40'           # Enable LCD and background.
        '3e 10 e0 00'           # Select joypad buttons.
        'f0 00 cb 47 20 fa'      # Wait for A press (active low).
        '78 2f 47 e0 47'        # Invert palette and save it for the next press.
        'f0 00 cb 47 28 fa'      # Wait for A release.
        '18 ed'                 # Poll again.
    )
    rom[0x150:0x150 + len(program)] = program
    rom[0x14e:0x150] = (sum(rom) & 0xffff).to_bytes(2, 'big')
    return bytes(rom)
