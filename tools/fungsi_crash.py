# fungsi_crash.py <folder generated/game> <file keluaran> <alamat hex>...
# Menyalin kode hasil rekompilasi dari fungsi yang memuat tiap alamat (dari crash_*.log) ke file keluaran.
# Keluarannya kode game: simpan hanya di repo private, jangan dicetak ke log Actions.
import bisect, glob, re, sys

src, out, wanted = sys.argv[1], sys.argv[2], sys.argv[3:]
# tahap 6: fungsi di stack thread 0x14 saat macet (alamat dari argumen)
loop = '00000000'
refs = []
# ditulis di sini juga, supaya build.yml lama di repo tidak perlu diganti
wanted = ('000B03FF 0004FC00 004AF9BD 0023CEE5 0047538B 0005D300 '
          '002203B8 00220441 00241956 004AC348 004ADBB0 004AEA5D '
          '001F9730 001FEBDD 001FDBC8 002BA06A 001BC935 001C1A2D 001C197A 001C191A 002BA7EA 001B6337 '
          '001FC487 001FCAA6 002BA000 002BA090 002B9F90 00474DA0 001FC070 0030F090 002476B2 '
          '00344AD0 0034F211').split()
head = re.compile(r'^X86_FUNC\(__imp__sub_([0-9A-Fa-f]{8})\)')
funcs = {}
for path in glob.glob(src + '/x86_recomp.*.cpp'):
    body = None
    with open(path, encoding='utf8', errors='replace') as f:
        for line in f:
            m = head.match(line)
            if m:
                body = funcs[int(m.group(1), 16)] = []
            if body is not None:
                body.append(line)
                if line.startswith('}'):
                    body = None
starts = sorted(funcs)
done = set()
with open(out, 'w', encoding='utf8') as o:
    for text in wanted:
        a = int(text, 16)
        i = bisect.bisect_right(starts, a) - 1
        if i < 0:
            o.write('// %08X: tidak ditemukan\n' % a)
            continue
        s = starts[i]
        o.write('// %08X ada di sub_%08X\n' % (a, s))
        if s not in done:
            done.add(s)
            o.writelines(funcs[s])
            o.write('\n')
    for s in starts:
        if s not in done and any(r in line for line in funcs[s] for r in refs):
            done.add(s)
            o.write('// menulis +0x3A0: sub_%08X\n' % s)
            o.writelines(funcs[s])
            o.write('\n')
    # fungsi yang dipanggil tepat sebelum alamat balik teratas, beserta anak-anaknya (dua tingkat)
    call = re.compile(r'sub_([0-9A-F]{8})\(ctx, base\)')
    mark = 'X86_PUSH32(0x%Xu); sub_' % int(loop, 16)
    level = [int(call.search(l[l.index(mark):]).group(1), 16) for f in funcs.values() for l in f if mark in l]
    for depth in range(3):
        nxt = []
        for s in level:
            if s in funcs and s not in done and len(done) < 25:
                done.add(s)
                o.write('// dipanggil dari rantai %s: sub_%08X\n' % (loop, s))
                o.writelines(funcs[s])
                o.write('\n')
                nxt += [int(x, 16) for l in funcs[s] for x in call.findall(l)]
        level = nxt
print('fungsi_crash: %d fungsi disalin' % len(done))
