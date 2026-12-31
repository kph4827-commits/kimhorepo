/* Kimho original motion-frame index compute ABI, version 1.
 * CPU workgroup simulator; no driver, GPU hardware or third-party code.
 * Each active lane writes one frame-major uint32 in little-endian order.
 * Return 0 on success, 1 for invalid shape, 2 for invalid offset.
 * Validate the complete command before writing any output.
 */
#include <stdint.h>
#include <stddef.h>

int kimho_motion_frame_indices_v1(const uint32_t *offsets,
                                 uint32_t characters, uint32_t frames,
                                 uint32_t lanes, uint32_t groups,
                                 uint8_t *output, size_t output_bytes)
{
    if (!offsets || !output || characters < 1u || characters > 128u ||
        frames < 2u || frames > 24u || lanes < 4u || lanes > 256u ||
        (lanes & (lanes - 1u)) != 0u) {
        return 1;
    }
    const uint32_t active = characters * frames;
    if (groups != (active + lanes - 1u) / lanes ||
        output_bytes != (size_t)active * 4u) {
        return 1;
    }
    for (uint32_t c = 0; c < characters; ++c) {
        if (offsets[c] > 100001u - frames) return 2;
    }
    for (uint32_t group = 0; group < groups; ++group) {
        for (uint32_t lane = 0; lane < lanes; ++lane) {
            const uint32_t id = group * lanes + lane;
            if (id >= active) continue;
            const uint32_t frame = id / characters;
            const uint32_t character = id % characters;
            const uint32_t index = offsets[character] + frame;
            uint8_t *dst = output + (size_t)id * 4u;
            dst[0] = (uint8_t)(index & 0xffu);
            dst[1] = (uint8_t)((index >> 8u) & 0xffu);
            dst[2] = (uint8_t)((index >> 16u) & 0xffu);
            dst[3] = (uint8_t)((index >> 24u) & 0xffu);
        }
    }
    return 0;
}
