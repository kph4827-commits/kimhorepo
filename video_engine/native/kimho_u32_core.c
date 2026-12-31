/* Original Kimho u32 ALU ISA v1 CPU reference backend (C99).
 * Buffers contain n lanes; dst is the previous value for inactive lanes.
 * Return 0 on success, 1 invalid argument. No writes before validation.
 * Caller provides non-overlapping valid buffers, n <= 256. Not GPU hardware.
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
