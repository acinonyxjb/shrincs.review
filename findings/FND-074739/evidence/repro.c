#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <goldilocks.h>
#include <goldilocks/ed448.h>
static const uint8_t L[57]={0xf3,0x44,0x58,0xab,0x92,0xc2,0x78,0x23,0x55,0x8f,0xc5,0x8d,0x72,0xc2,0x6c,0x21,0x90,0x36,0xd6,0xae,0x49,0xdb,0x4e,0xc4,0xe9,0x23,0xca,0x7c,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0x3f,0x00};
static int add_l(uint8_t out[57],const uint8_t sigS[57]){
  unsigned carry=0;
  for(int i=0;i<57;i++){unsigned s=(unsigned)sigS[i]+L[i]+carry;out[i]=s&0xff;carry=s>>8;}
  return carry;
}
int main(){
  uint8_t sk[57]; for(int i=0;i<57;i++) sk[i]=(uint8_t)(i*7+3);
  uint8_t pk[57],sig[114],sig2[114]; const uint8_t msg[]="abc"; const uint8_t ctx[]="";
  goldilocks_ed448_derive_public_key(pk,sk);
  goldilocks_ed448_sign(sig,sk,pk,msg,3,0,ctx,0);
  int r1=goldilocks_ed448_verify(sig,pk,msg,3,0,ctx,0);
  memcpy(sig2,sig,114); int carry=add_l(sig2+57,sig+57);
  int r2=goldilocks_ed448_verify(sig2,pk,msg,3,0,ctx,0);
  printf("orig=%d carry=%d plusL=%d\n",r1,carry,r2);
  printf("SplusL_hex="); for(int i=0;i<57;i++)printf("%02x",sig2[57+i]); printf("\n");
  return 0;
}
