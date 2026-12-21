"""Bedrock structure encoder for Phoenix Awakening, including stocked launchers."""
import struct

import numpy as np

import generate_skyline_cyclone as nbt
from tidal_kingdom_loading import int_list_payload


def launcher(index, x, y, z, gold):
    def colors(key, values):
        return nbt.tag_header(7, key) + struct.pack('<i', len(values)) + bytes(values)

    # Bedrock uses dye damage indices. Use a gold star or a large scarlet ball.
    explosion = (colors('FireworkColor', [11, 14] if gold else [1, 14])
                 + colors('FireworkFade', [0, 11] if gold else [11])
                 + nbt.tag_byte('FireworkFlicker', int(gold))
                 + nbt.tag_byte('FireworkTrail', 1)
                 + nbt.tag_byte('FireworkType', 2 if gold else 1))
    fireworks = nbt.tag_byte('Flight', 2) + nbt.tag_compound_list('Explosions', [explosion])
    stack = (nbt.tag_string('Name', 'minecraft:firework_rocket') + nbt.tag_byte('Count', 64)
             + nbt.tag_byte('Slot', 0) + nbt.tag_header(2, 'Damage') + b'\x00\x00'
             + nbt.tag_byte('WasPickedUp', 0)
             + nbt.tag_compound('tag', nbt.tag_compound('Fireworks', fireworks)))
    data = (nbt.tag_string('id', 'Dispenser') + nbt.tag_byte('isMovable', 1)
            + nbt.tag_int('x', x) + nbt.tag_int('y', y) + nbt.tag_int('z', z)
            + nbt.tag_compound_list('Items', [stack]))
    return nbt.tag_compound(str(index), nbt.tag_compound('block_entity_data', data))


def encode(a, blocks, inventory):
    layers = (nbt.tag_header(9, 'block_indices') + b'\x09' + struct.pack('<i', 2)
              + int_list_payload(a) + int_list_payload(np.full(a.shape, -1, dtype=np.int32)))
    default = (nbt.tag_compound_list('block_palette', [nbt.palette_entry(b) for b in blocks])
               + nbt.tag_compound('block_position_data', inventory))
    structure = (layers + nbt.tag_compound_list('entities', [])
                 + nbt.tag_compound('palette', nbt.tag_compound('default', default)))
    return (b'\x0a\x00\x00' + nbt.tag_int('format_version', 1) + nbt.tag_int_list('size', list(a.shape))
            + nbt.tag_compound('structure', structure)
            + nbt.tag_int_list('structure_world_origin', [0, 0, 0]) + b'\x00')
