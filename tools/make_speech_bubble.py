"""보스 대사 말풍선(hud.BossIntroLine)에 쓰는 도트 그림을 만든다: 왼쪽 끝 · 가운데(늘려 쓴다) · 오른쪽 끝 · 아래로 향한 꼬리.
배경 팔레트에 맞춘 어두운 남색 바탕에 회청색 테두리. 결과: Resources/ui/speech_*.png
"""
from PIL import Image, ImageDraw

OUT = 'Resources/ui/'
BORDER = (118, 128, 152, 255)
FILL = (14, 18, 36, 255)
H, CAP = 24, 10

body = Image.new('RGBA', (40, H), (0, 0, 0, 0))
d = ImageDraw.Draw(body)
d.rounded_rectangle((0, 0, 39, H - 1), radius=5, fill=BORDER)
d.rounded_rectangle((1, 1, 38, H - 2), radius=4, fill=FILL)
body.crop((0, 0, CAP, H)).save(OUT + 'speech_l.png')
body.crop((18, 0, 22, H)).save(OUT + 'speech_m.png')
body.crop((40 - CAP, 0, 40, H)).save(OUT + 'speech_r.png')

tail = Image.new('RGBA', (14, 9), (0, 0, 0, 0))
d = ImageDraw.Draw(tail)
d.polygon([(0, 0), (13, 0), (7, 8)], fill=BORDER)
d.polygon([(2, 0), (11, 0), (7, 5)], fill=FILL)
tail.save(OUT + 'speech_tail.png')
