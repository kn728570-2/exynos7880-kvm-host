#!/usr/bin/env python3
"""Independent scalar fixed-vector oracle, NOT derived from guest/QEMU runtime."""
from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent
# NIST FIPS-197 AES-128 known answer test: 001122..ff encrypted with 000102..0f -> 69c4e0...
key=bytes.fromhex("000102030405060708090a0b0c0d0e0f")
aes_plain=bytes.fromhex("00112233445566778899aabbccddeeff")
aes_expected=bytes.fromhex("69c4e0d86a7b0430d8cdb78070b4c55a")
sbox=bytes.fromhex(
"637c777bf26b6fc53001672bfed7ab76 ca82c97dfa5947f0add4a2af9ca472c0 "
"b7fd9326363ff7cc34a5e5f171d83115 04c723c31896059a071280e2eb27b275 "
"09832c1a1b6e5aa0523bd6b329e32f84 53d100ed20fcb15b6acbbe394a4c58cf "
"d0efaafb434d338545f9027f503c9fa8 51a3408f929d38f5bcb6da2110fff3d2 "
"cd0c13ec5f974417c4a77e3d645d1973 60814fdc222a908846eeb814de5e0bdb "
"e0323a0a4906245cc2d3ac629195e479 e7c8376d8dd54ea96c56f4ea657aae08 "
"ba78252e1ca6b4c6e8dd741f4bbd8b8a 703eb5664803f60e613557b986c11d9e "
"e1f8981169d98e949b1e87e9ce5528df 8ca1890dbfe6426841992d0fb054bb16")
assert len(sbox)==256,len(sbox)
def xtime(x): return ((x<<1)^ (0x1b if x&0x80 else 0))&255
round_keys=[key]
cur=bytearray(key)
rcon=1
for i in range(1,11):
    t=list(cur[13:16])+[cur[12]]
    t=[sbox[x] for x in t]
    t[0]^=rcon
    for j in range(4):cur[j]^=t[j]
    for j in range(4,16):cur[j]^=cur[j-4]
    round_keys.append(bytes(cur))
    rcon=xtime(rcon)
assert len(round_keys)==11
# AES independent reference (column-major FIPS state).
state=[x^y for x,y in zip(aes_plain,round_keys[0])]
for rr in range(1,11):
    state=[sbox[x] for x in state]
    for row in (1,2,3):
        rowvals=[state[row+4*c] for c in range(4)]
        rowvals=rowvals[row:]+rowvals[:row]
        for c in range(4):state[row+4*c]=rowvals[c]
    if rr<10:
        for c in range(4):
            b=state[4*c:4*c+4]
            for r in range(4):
                state[4*c+r]=(xtime(b[r])^xtime(b[(r+1)%4])^b[(r+1)%4]^b[(r+2)%4]^b[(r+3)%4])&255
    state=[x^y for x,y in zip(state,round_keys[rr])]
assert bytes(state)==aes_expected,(bytes(state).hex(),aes_expected.hex())
MASK=0xffffffff
ror=lambda v,n: ((v>>n)|(v<<(32-n)))&MASK
S0=lambda x:ror(x,2)^ror(x,13)^ror(x,22)
S1=lambda x:ror(x,6)^ror(x,11)^ror(x,25)
s0=lambda x:ror(x,7)^ror(x,18)^(x>>3)
CH=lambda x,y,z:(x&y)^((~x)&z)
MAJ=lambda x,y,z:(x&y)^(x&z)^(y&z)
a=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a]
e=[0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
wk=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5]
sha_d=a.copy(); sha_n=e.copy()
for i in range(4):
    t=(sha_n[3]+S1(sha_n[0])+CH(*sha_n[:3])+wk[i])&MASK
    sha_n=[(sha_d[3]+t)&MASK,sha_n[0],sha_n[1],sha_n[2]]
    sha_d=[(t+S0(sha_d[0])+MAJ(*sha_d[:3]))&MASK,sha_d[0],sha_d[1],sha_d[2]]
sha_h_expected=sha_d
su_d=[0x61626380,0,0,0]
su_m=[0,0,0,0]
sha_su_expected=[
 (su_d[0]+s0(su_d[1]))&MASK,
 (su_d[1]+s0(su_d[2]))&MASK,
 (su_d[2]+s0(su_d[3]))&MASK,
 (su_d[3]+s0(su_m[0]))&MASK,
]
# non-trivial schedule vector: canonical input chosen to ensure nonzero output.
su_d=[0x61626380,0x80000000,0x01234567,0x89abcdef]
su_m=[0xfedcba98,0x13579bdf,0x12345678,0xabcdef01]
sha_su_expected=[(su_d[i]+s0((su_d+[su_m[0]])[i+1]))&MASK for i in range(4)]
pm_a=0x123456789abcdef0
pm_b=0xfedcba9876543210
pm=0
for i in range(64):
    if (pm_b>>i)&1:pm ^= pm_a<<i
assert pm.bit_length()<=128
contents={
'aes':{'key':key.hex(),'plaintext':aes_plain.hex(),'ciphertext':aes_expected.hex(),'round_keys':[x.hex() for x in round_keys]},
'sha256h':{'abcd':a,'efgh':e,'wk':wk,'expected':sha_h_expected},
'sha256su0':{'d':su_d,'m':su_m,'expected':sha_su_expected},
'pmull':{'a':hex(pm_a),'b':hex(pm_b),'expected':hex(pm)},
'origin':'independent Python scalar AES/FIPS-197 block, SHA256 quarter-round equations, SHA256 schedule sigma0, GF(2) carryless multiply'}
j=P/'sealed_expected_vectors.json'
assert not j.exists()
j.write_text(json.dumps(contents,indent=2)+'\n')
def bytes_c(name,bs):
    return 'static const unsigned char __attribute__((aligned(16))) '+name+'['+str(len(bs))+']={'+','.join('0x%02x'%b for b in bs)+'};\n'
def words_c(name,lst):
    return 'static const uint32_t __attribute__((aligned(16))) '+name+'[4]={'+','.join('0x%08xu'%x for x in lst)+'};\n'
s='#pragma once\n#include <stdint.h>\n'
s+=bytes_c('aes_plain',aes_plain)+bytes_c('aes_expected',aes_expected)+bytes_c('aes_round_keys',b''.join(round_keys))
s+=words_c('sha_h_initial',a)+words_c('sha_h_efgh',e)+words_c('sha_h_wk',wk)+words_c('sha_h_expected',sha_h_expected)
s+=words_c('sha_su_initial',su_d)+words_c('sha_su_next',su_m)+words_c('sha_su_expected',sha_su_expected)
s+=f'static const uint64_t __attribute__((aligned(16))) pmull_a=0x{pm_a:016x}ULL;\nstatic const uint64_t __attribute__((aligned(16))) pmull_b=0x{pm_b:016x}ULL;\n'
s+=f'static const uint64_t __attribute__((aligned(16))) pmull_expected[2]={{0x{pm & ((1<<64)-1):016x}ULL,0x{pm>>64:016x}ULL}};\n'
h=P/'sealed_expected_vectors.h'
assert not h.exists()
h.write_text(s)
print('FIPS_AES_KAT',aes_expected.hex())
print('SHA256H',list(map(hex,sha_h_expected)))
print('SHA256SU0',list(map(hex,sha_su_expected)))
print('PMULL',hex(pm))
print('EXPECTED_JSON_SHA256',hashlib.sha256(j.read_bytes()).hexdigest())
