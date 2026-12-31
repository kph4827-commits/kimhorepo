/* Original Kimho u32 ALU ISA v1 CPU reference backend (C99).
 * Buffers contain n lanes; dst is the previous value for inactive lanes.
 * Return 0 on success, 1 invalid argument. No writes before validation.
 * Caller provides valid buffers (exact operand/dst alias is allowed, not partial overlap), n <= 256. Not GPU hardware.
 */
#include <stdint.h>
#include <stddef.h>

int kimho_u32_execute_v1(uint32_t op, uint32_t n,
                        const uint32_t *a,const uint32_t *b,
                        const uint8_t *mask,uint32_t *dst) {
    if (op>=12u || n==0u || n>256u || !a || !b || !mask || !dst) return 1;
    for(uint32_t i=0;i<n;i++) if(mask[i]>1u) return 1;
    for(uint32_t i=0;i<n;i++) {
        if(!mask[i]) continue;
        uint32_t x=a[i],y=b[i],z=0;
        switch(op) {
        case 0: z=(uint32_t)((uint64_t)x+y); break;
        case 1: z=(uint32_t)((uint64_t)x-y); break;
        case 2: z=(uint32_t)((uint64_t)x*y); break;
        case 3: z=x&y; break;
        case 4: z=x|y; break;
        case 5: z=x^y; break;
        case 6: z=(uint32_t)((uint64_t)x<<(y&31u)); break;
        case 7: z=x>>(y&31u); break;
        case 8: z=(uint32_t)(x<y); break;
        case 9: z=(uint32_t)(x==y); break;
        case 10: z=x<y?x:y; break;
        case 11: z=x>y?x:y; break;
        }
        dst[i]=z;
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
    for(uint32_t i=0;i<n;i++) if(mask[i]>1u) return 1;
    for(uint32_t i=0;i<count;i++) if(words[i]>=8192u || (words[i]&15u)>=12u) return 1;
    for(uint32_t i=0;i<count;i++) {
        uint32_t w=words[i],op=w&15u,dst=(w>>4)&7u,a=(w>>7)&7u,b=(w>>10)&7u;
        if(kimho_u32_execute_v1(op,n,bank+a*n,bank+b*n,mask,bank+dst*n)) return 1;
    }
    return 0;
}
