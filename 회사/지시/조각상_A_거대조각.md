# 조각상 A: 거대한 조각 (공통 지시 `회사/지시/조각상_공통.md` 를 먼저 읽는다)

파일: `models/statues_colossal.py` → `models/StatuesA.fbx` + `models/StatuesA.json`.
**발(Giant_Foot)은 만들지 않는다**(2026-12-23 사용자가 지우라고 함). 지열지대 것(Giant_Head, Giant_Hand) 먼저, 성역 것(Colossus…)은 나중. Colossus 의 발은 긴 옷자락에 대부분 덮이게 한다.

| 틀 | 크기(폭x, 폭y, 높이z) | 참고 | 재질 |
|---|---|---|---|
| Giant_Hand | 16 × 12 × 19 | 콘스탄티누스 거상의 손(검지를 위로): 손바닥 두덩, 마디 주름, 손톱, 손목에서 부러짐 | MarbleDark, Marble, BasaltLight(바위 받침) |
| Giant_Head | 22 × 20 × 16 | 콘스탄티누스 거상의 머리: 큰 눈과 겹눈꺼풀·눈동자 새김, 매부리코, 턱 갈라짐, 이마를 덮은 낫 모양 머리칼 다발, 귀. **바위에 비스듬히 기댄 채**(옛것처럼 옆으로 누워 반쯤 묻힘, 얼굴이 잘 보이게) | MarbleDark, Marble, BasaltLight |
| Colossus_Head | 17.5 × 20 × 17 | 성역 것: 로마가 아니라 이집트·메소포타미아 섞인 옛 왕(멤논 거상·람세스 흉상): 띠 관, 감은 듯한 눈, 도톰한 다문 입. 비스듬히 박힘 | Stone, Stone2, Weather |
| Colossus_Hand | 17.5 × 24 × 6 | 손바닥을 위로 하고 땅에 떨어진 손(거상 조각), 손가락이 살짝 굽음, 엄지두덩 | Stone, Stone2, Weather |
| Colossus | 26 × 26 × 38 | 받침 14 위, 허리에서 부러진 거상의 두 발과 긴 옷 아랫도리(앉은 멤논 거상·바르베리니 토가상 아랫단의 주름). 받침은 옛 틀의 돌 쌓기 느낌을 `box` 로 | Stone, Stone2, Stone3, Weather |

부러진 면은 결이 있는 거친 돌(평평한 원 금지). 성역은 단색 폐허 양식이라 재질 차이가 약하다 — 모양으로 승부.
