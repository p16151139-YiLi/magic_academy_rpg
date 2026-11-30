"""Fetch an OFL-licensed Noto Sans Traditional Chinese font for game builds.
Run from your project root with: python tools/install_tc_font.py
The font file is downloaded from Google's official open-source font repository,
not included in the distributed project ZIP.
"""
from pathlib import Path
from urllib.request import urlopen, Request

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'assets/fonts/NotoSansTC-Regular.ttf'
OFL = ROOT / 'assets/fonts/NotoSansTC-OFL.txt'
FONT_URL = 'https://raw.githubusercontent.com/google/fonts/main/ofl/notosanstc/NotoSansTC%5Bwght%5D.ttf'
OFL_URL = 'https://raw.githubusercontent.com/google/fonts/main/ofl/notosanstc/OFL.txt'


def _get(url):
    req=Request(url,headers={'User-Agent':'MagicAcademy-OpenFontInstaller/1.0'})
    with urlopen(req,timeout=75) as resp:
        return resp.read()


def install():
    if DEST.is_file() and DEST.stat().st_size >= 100_000:
        print('繁中文字型已存在：',DEST)
        return DEST
    payload=_get(FONT_URL)
    if not (100_000 < len(payload) < 70_000_000 and payload[:4] in (b'\x00\x01\x00\x00', b'OTTO',b'true')):
        raise RuntimeError('下載的檔案不是有效 TrueType / OpenType 字型；停止建置')
    license_text=_get(OFL_URL).decode('utf-8')
    if 'SIL OPEN FONT LICENSE' not in license_text.upper():
        raise RuntimeError('字型授權資訊驗證失敗；停止建置')
    DEST.parent.mkdir(parents=True,exist_ok=True)
    temp=DEST.with_suffix('.tmp')
    temp.write_bytes(payload)
    temp.replace(DEST)
    OFL.write_text(license_text,encoding='utf-8')
    print('已取得繁中文字型與 SIL OFL 授權文件，大小：',len(payload))
    return DEST


if __name__=='__main__':
    install()
