/* Original Kimho u32 ALU ISA v1 CPU reference backend (C99).
 * Buffers contain n lanes; dst is the previous value for inactive lanes.
 * Return 0 on success, 1 invalid argument. No writes before validation.
 * Caller provides valid buffers (exact operand/dst alias is allowed, not partial overlap), n <= 256. Not GPU hardware.
 */
#include <stdint.h>
#include <stddef.h>

static inline uint32_t lane_op(uint32_t op,uint32_t x,uint32_t y) {
    switch(op) {
    case 0: return (uint32_t)((uint64_t)x+y);
    case 1: return (uint32_t)((uint64_t)x-y);
    case 2: return (uint32_t)((uint64_t)x*y);
    case 3: return x&y;
    case 4: return x|y;
    case 5: return x^y;
    case 6: return (uint32_t)((uint64_t)x<<(y&31u));
    case 7: return x>>(y&31u);
    case 8: return (uint32_t)(x<y);
    case 9: return (uint32_t)(x==y);
    case 10: return x<y?x:y;
    case 11: return x>y?x:y;
    default: return 0; /* all public entry points prevalidate opcode */
    }
}

int kimho_u32_execute_v1(uint32_t op, uint32_t n,
                        const uint32_t *a,const uint32_t *b,
                        const uint8_t *mask,uint32_t *dst) {
    if (op>=12u || n==0u || n>256u || !a || !b || !mask || !dst) return 1;
    for(uint32_t i=0;i<n;i++) if(mask[i]>1u) return 1;
    for(uint32_t i=0;i<n;i++) {
        if(!mask[i]) continue;
        dst[i]=lane_op(op,a[i],b[i]);
    }
    return 0;
}

/* Register bank: 8 contiguous vectors, each of n uint32 values.
 * Whole instruction stream and mask validated before the first write.
 * Instructions and mask must not overlap the bank. Each lane only reads
 * itself, so in-place writes and source/destination aliasing are safe.
 */
int kimho_u32_program_v1(uint32_t n,uint32_t count,const uint16_t *words,
                        const uint8_t *mask,uint32_t *bank) {
    if (!n || n>256u || !count || count>64u || !words || !mask || !bank) return 1;
    uint32_t active=0;
    for(uint32_t i=0;i<n;i++) {
        if(mask[i]>1u) return 1;
        active+=mask[i];
    }
    for(uint32_t i=0;i<count;i++) if(words[i]>=8192u || (words[i]&15u)>=12u) return 1;
    if(!active) return 0;
    /* Dense and short programs retain the tested vector-major path. The
     * sparse path reduces mask scans/traffic for divergence-heavy workloads.
     * This conservative break-even heuristic is CPU-specific, not hardware. */
    if(n<16u || count<4u || active*4u>n) {
        for(uint32_t i=0;i<count;i++) {
            uint32_t w=words[i],op=w&15u,dst=(w>>4)&7u,a=(w>>7)&7u,b=(w>>10)&7u;
            if(kimho_u32_execute_v1(op,n,bank+a*n,bank+b*n,mask,bank+dst*n)) return 1;
        }
        return 0;
    }
    /* No cross-lane operations exist in ISA v1. Decode once, then keep
     * the eight registers local to each active lane for the whole program.
     * Load only registers read before their first write; write back only
     * registers assigned by the program. Inactive lanes are untouched. */
    uint8_t ops[64],dest[64],srca[64],srcb[64];
    uint32_t initialized=0u,needed=0u;
    for(uint32_t i=0;i<count;i++) {
        uint32_t w=words[i];
        ops[i]=(uint8_t)(w&15u);dest[i]=(uint8_t)((w>>4)&7u);
        srca[i]=(uint8_t)((w>>7)&7u);srcb[i]=(uint8_t)((w>>10)&7u);
        needed|=((1u<<srca[i])|(1u<<srcb[i]))&~initialized;
        initialized|=1u<<dest[i];
    }
    for(uint32_t lane=0;lane<n;lane++) {
        if(!mask[lane]) continue;
        uint32_t local[8]={0};
        for(uint32_t r=0;r<8u;r++) if(needed&(1u<<r)) local[r]=bank[r*n+lane];
        for(uint32_t i=0;i<count;i++)
            local[dest[i]]=lane_op(ops[i],local[srca[i]],local[srcb[i]]);
        for(uint32_t r=0;r<8u;r++) if(initialized&(1u<<r)) bank[r*n+lane]=local[r];
    }
    return 0;
}
