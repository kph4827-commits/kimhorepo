/* Original C99 signed int8 tile, bounded exact int32 LE ABI.
 * A row-major, B column-major, output row-major. No buffer overlap.
 * Validate all shape/length/pointer arguments before first output write.
 */
#include <stdint.h>
#include <stddef.h>
int kimho_i8_tile_v1(uint32_t rows,uint32_t cols,uint32_t k,
                     const int8_t *a,size_t a_len,const int8_t *b,size_t b_len,
                     uint8_t *out,size_t out_len) {
    if(!rows || rows>32u || !cols || cols>32u || !k || k>1024u || !a || !b || !out ||
       a_len!=(size_t)rows*k || b_len!=(size_t)cols*k || out_len!=(size_t)rows*cols*4u) return 1;
    for(uint32_t r=0;r<rows;r++) {
        for(uint32_t c=0;c<cols;c++) {
            int32_t sum=0;
            for(uint32_t j=0;j<k;j++) sum+=(int32_t)a[r*k+j]*(int32_t)b[c*k+j];
            uint32_t v=(uint32_t)sum;size_t i=((size_t)r*cols+c)*4u;
            out[i]=(uint8_t)v;out[i+1]=(uint8_t)(v>>8);out[i+2]=(uint8_t)(v>>16);out[i+3]=(uint8_t)(v>>24);
        }
    }
    return 0;
}
