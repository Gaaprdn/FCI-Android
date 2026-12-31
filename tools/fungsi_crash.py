# fungsi_crash.py <folder generated/game> <file keluaran> <alamat hex>...
# Menyalin kode hasil rekompilasi dari fungsi yang memuat tiap alamat (dari crash_*.log) ke file keluaran.
# Keluarannya kode game: simpan hanya di repo private, jangan dicetak ke log Actions.
import bisect, glob, re, sys

src, out, wanted = sys.argv[1], sys.argv[2], sys.argv[3:]
# tahap 3: crash sub_00513060 (baca/tulis alamat 0x8704) dan pemanggilnya
wanted = ['00513060', '00220441', '001FD825', '0021FA0B', '001FCA4B', '00012453']
refs = []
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
            o.write('// memakai batas pool: sub_%08X\n' % s)
            o.writelines(funcs[s])
            o.write('\n')
print('fungsi_crash: %d fungsi disalin' % len(done))
