/* Kimho original motion-frame index compute ABI, version 1.
 * CPU workgroup simulator; no driver, GPU hardware or third-party code.
 * Each active lane writes one frame-major uint32 in little-endian order.
 * Return 0 on success, 1 for invalid shape, 2 for invalid offset.
 * Validate the complete command/batch before writing any output.
 */
#include <stdint.h>
#include <stddef.h>

static int valid_shape(uint32_t characters, uint32_t frames,
                       uint32_t lanes, uint32_t groups)
{
    if (characters < 1u || characters > 128u || frames < 2u || frames > 24u ||
        lanes < 4u || lanes > 256u || (lanes & (lanes - 1u)) != 0u) return 0;
    const uint32_t active = characters * frames;
    return groups == (active + lanes - 1u) / lanes;
}

static int valid_offsets(const uint32_t *offsets, uint32_t characters, uint32_t frames)
{
    for (uint32_t c = 0; c < characters; ++c) {
        if (offsets[c] > 100001u - frames) return 0;
    }
    return 1;
}

static void write_motion(const uint32_t *offsets, uint32_t characters,
                         uint32_t frames, uint32_t lanes, uint32_t groups,
                         uint8_t *output)
{
    const uint32_t active = characters * frames;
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
}

int kimho_motion_frame_indices_v1(const uint32_t *offsets,
                                 uint32_t characters, uint32_t frames,
                                 uint32_t lanes, uint32_t groups,
                                 uint8_t *output, size_t output_bytes)
{
    if (!offsets || !output || !valid_shape(characters, frames, lanes, groups) ||
        output_bytes != (size_t)characters * frames * 4u) return 1;
    if (!valid_offsets(offsets, characters, frames)) return 2;
    write_motion(offsets, characters, frames, lanes, groups, output);
    return 0;
}

/* Flat descriptors [characters,frames,lanes,groups] and concatenated offsets.
 * Each job has its own workgroup dimensions. Output concatenates the exact
 * legacy buffers. At most 256 jobs, no dynamic allocation in the kernel.
 * Caller provides disjoint input/output memory of the specified lengths.
 */
int kimho_motion_batch_v1(const uint32_t *offsets, size_t offset_count,
                          const uint32_t *descriptors, size_t descriptor_count,
                          uint8_t *output, size_t output_bytes)
{
    if (!offsets || !descriptors || !output || descriptor_count < 4u ||
        descriptor_count > 1024u || descriptor_count % 4u != 0u ||
        offset_count < 1u || offset_count > 32768u) return 1;
    size_t off = 0u, out = 0u;
    for (size_t i = 0; i < descriptor_count; i += 4u) {
        const uint32_t c = descriptors[i], f = descriptors[i+1u];
        if (!valid_shape(c, f, descriptors[i+2u], descriptors[i+3u])) return 1;
        const size_t bytes = (size_t)c * f * 4u;
        if ((size_t)c > offset_count-off || bytes > output_bytes-out) return 1;
        if (!valid_offsets(offsets+off, c, f)) return 2;
        off += c;
        out += bytes;
    }
    if (off != offset_count || out != output_bytes) return 1;
    off = out = 0u;
    for (size_t i = 0; i < descriptor_count; i += 4u) {
        const uint32_t c = descriptors[i], f = descriptors[i+1u];
        write_motion(offsets+off, c, f, descriptors[i+2u], descriptors[i+3u], output+out);
        off += c;
        out += (size_t)c * f * 4u;
    }
    return 0;
}
