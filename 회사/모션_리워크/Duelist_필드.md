# 결투사 필드 모션 한 벌 (2026-12-13, 모션및이펙트)

사양: `회사/필드_전투돌입_사양.md` · 점검표: `회사/모션_이펙트_리워크_사양.md`(M1~M6-1, E1~E4)

## 1. 자료 모양

파일 `src/shared/Combat/FieldMotions/Duelist.luau`. 이 파일은 생성기 `tools/combat/design/duelist_field_gen.py`가 쓴다. 손으로 고치지 말 것. 파일 머리 주석에 필드 애니메이터가 읽을 모양을 다 적어 두었다.

```
{
  Carry   = { Mode = "Hand" }          -- 무기를 평소 어떻게 지니나(아래 2)
  Stance  = 자세 표                     -- 기본 자세(버릇이 안 덮는 관절의 바탕)
  Idle    = 모션(Loop)
  Walk    = 모션(Loop) + Speed = 5      -- 이 속도로 재생하면 디딘 발이 안 미끄러진다
  Run     = 모션(Loop) + Speed = 16
  Jump    = 모션(한 번)  Fall = 모션(Loop)  Land = 모션(한 번)
  Sit     = 모션(Loop)                  -- Seat 가 둔 HRP 그대로(Root 0)
  Combo   = { 1타, 2타, 3타 }            -- 각 타 = 모션 + Events(Hit·Trail·Stop) + Window{열림,닫힘} + Cancel
  Fidgets = { 모션 }                    -- 적힌 관절만 덮음(CombatAnimator:Fidget 과 같음)
}
```

- 모션 하나는 전투 모션과 키 모양이 같다(MotionMath: Duration·Loop·Smooth·BlendIn·BlendOut·Keys·Events).
- 팔다리는 숨은 윗팔·허벅지 모델(M3)을 쓴다. 평소 길이는 0이고, 센 박에서만 떨어진다.
- 내보내기: `export_motions.luau` → `motions.json` 의 `Duelist.Field`. 옛 출력 이름은 그대로다.

## 2. 무기 방식: 늘 손에 든다(`Carry = { Mode = "Hand" }`)

이유:
1. 결투사의 정체성은 "칼끝으로 겨누고 있는 사람"이다(대기 = 오른손 겨눔). 칼을 차면 그 실루엣이 사라진다.
2. R6 다리는 한 덩이로 크게 흔들린다. 4.5 스터드 레이피어를 허리에 차면 걷기·뛰기 내내 다리를 뚫는다(등에 메도 뛰기 박에서 팔과 겹친다).
3. `CombatWeapons.luau`를 손대지 않아도 된다(옛 동작이 그대로 유지된다). 뽑기 박이 없으니 1타가 바로 나간다.

몸에 차는 직업이 생기면 쓸 모양을 머리 주석에 적어 두었다. 결투사는 쓰지 않는다:
- `{ Mode="Body", Part="Torso", At={…} }`
- 사건 `Draw`(1타) / `Sheathe`(끝)
- `CombatWeapons`의 `Hand="Back"`(Torso 모터) 장치를 그대로 쓰면 된다.

## 3. 모션별 길이·박

박 표기: 강 = [강], 중 = [중], 약 = [약]. 모든 키 줄에 `-- [박]` 주석이 있다.

| 모션 | 길이(초) | 되풀이 | 키 시각 → 박 | 늘이기(최대) |
|---|---|---|---|---|
| Idle | 3.6 | 예(매끈) | 0약 · 0.9강 · 1.4약 · 2.2중 · 2.85강 (강약중강약 + 칼끝 까딱) | 0 |
| Walk (Speed 5) | 0.787 | 예 | 반 주기: 0강 디딤 · .108약 · .198중 · .299강 밀어올림 · .355약 (× 좌우) | 0 |
| Run (Speed 16) | 0.6 | 예 | 반 주기: 0강 디딤 · .101약 · .163중 박차기 · .252강 뜀 (× 좌우) | 허벅지 0.6 · 윗팔 0.25 |
| Jump | 0.32 | | 0강 박참 · .13중 무릎 모음 · .32약 풀림(= Fall 첫 자세) | 허벅지 0.45 |
| Fall | 0.9 | 예 | 0약 · .24강 · .38약 · .6중 · .74강 (다리 번갈아 젓기) | 허벅지 0.2 |
| Land | 0.55 | | 0강 받음(앞뒤로 벌려 낮게) · .09약 · .26중 일어섬 · .55약 대기 | 허벅지 0.32 |
| Sit | 4.0 | 예(매끈) | 0약 · 1강 · 1.5약 · 2.4중 · 3.1강 (숨 + 오른발 까딱) | 0 |
| Combo 1타 | 0.5 | | 0약 · .16중 당김 · **.24강 찌름(Hit)** · .33중 · .5약 | 윗팔 0.22 |
| Combo 2타 | 0.7 | | 0약 · .08약 칼끝 감음 · .2중 · **.3강 반 런지(Hit)** · .42중 · .55약 · .7약 | 윗팔 0.36 · 허벅지 0.25 |
| Combo 3타 | 1.05 | | 0약 · .18중 모음 · .3약 버팀 · .335중 내딛음 · **.38강 런지(Hit, Stop 0.06)** · .55중 · .66약 · .78약 '흥' · 1.05약 | 윗팔 0.55 · 허벅지 0.5 |
| Fidget 물리네 | 1.7 | | 0약 · .3중 · .48강 한 바퀴 · .62약 받아 쥠 · .95중 까딱 · 1.7약 | 0 |

콤보 입력과 사건:

| 타 | 입력 창 | Cancel | 사건 |
|---|---|---|---|
| 1타 | 0.26~0.5 | 0.36 | Hit 0.24 |
| 2타 | 0.33~0.7 | 0.52 | Trail 0.18~0.46, Hit 0.3 |
| 3타 | 없음(마지막) | 0.8 | Trail 0.3~0.62, Hit 0.38, Stop 0.39 (0.06초) |

## 4. 사진

- 시트(모든 필드 모션 + 콤보 세 타의 타격 순간 네 방향): `tools/combat/out/field/sheet_Duelist_field.png`
- 칸별 사진: `tools/combat/out/field/Duelist_Field_<모션>.png`
  - 걷기·뛰기는 한 주기를 8칸으로 찍었다.
  - 콤보는 키마다 한 칸이다.
- 네 방향: `tools/combat/out/field/views_Duelist_Field_Combo_{1,2,3}.png`
- 다시 찍는 법: `bash tools/combat/render_class.sh Duelist Rapier field`. 이 명령은 export 를 먼저 돌린다.

## 5. 점검(모두 통과)

`python tools/combat/design/duelist_field_check.py` (새 파일). 1/120초 간격으로 모든 순간을 표본으로 잡아 본다:
- 발이 땅 아래로 들어가지 않는다. 땅을 디뎌야 할 키에서는 한 발 이상 닿는다.
- 걷기·뛰기에서 디딘 발이 Speed 대비 ±12% 안으로만 움직인다(미끄럼 없음).
- 칼날이 몸 부품 상자와 땅을 뚫지 않는다.
- 되풀이 이음매가 매끈하다. 걷기·뛰기에서 두 발이 각각 한 번씩 딛고 뜬다.
- 무기 각이 180° 넘게 건너뛰지 않는다(물리네는 일부러라 뺐다).
- 키마다 바뀐 관절이 4개 이상이다(M6).
- 간격이 고른 키가 셋 이어지지 않는다(M1). 박 주석이 있다.
- 콤보 크기가 1타 < 2타 < 3타 < 필살 순서다(M4).
- Hit < 입력 창 < 길이 순서가 맞다. 줄 끝은 LF 다.

지시된 검사도 모두 통과했다:
- `check_fx.py`
- `test_motion_math`
- `test_motion_import`: 필드 61키가 추가되어 1772 → 1833키
- `luau_parse_check`
- `selene` 경고 0
- `run_system_tests`

## 6. 판단 거리(내가 정해서 진행함 — 다르면 말해 달라)

1. **콤보 크기를 전투 스킬보다 작게 잡았다(M4).**
   - 필드 평타는 기본 공격이다. 그래서 3타(윗팔 0.55·허벅지 0.5)도 전투 v2의 삼단 찌르기 마지막(0.75)과 필살 검 끝을 쏘아라(1.0 / 팔 0.8)보다 작다.
   - 지금 `Motions/Duelist.luau`의 PointBlank 는 아직 옛 규칙(늘이기 0)이다. 그래서 점검은 사양의 필살 = 1.0 과 비교한다.
2. **이펙트는 칼 궤적(Trail)만 쓴다.**
   - `Fx/Common.Impact`에는 섬광(Flash)이 들어 있어서 뺐다(화면 섬광 금지 지시).
   - 바람(새 Fx 는 안 만듦): Common 에 섬광 없는 작은 "칼끝 불똥"(입자 3~5개, 0.1초) 하나가 있으면 3타 Hit 에 쓰겠다.
3. **걷기 기준 속도는 5 다.** 스틱을 덜 민 느린 이동으로 잡았다. 게임에 걷기 구분이 없으면 Walk 는 안 써도 되고, 약 10 스터드/초 아래에서만 쓰면 된다.
4. **착지는 쪼그림 대신 앞뒤 벌림이다.** R6 다리는 종아리 한 덩이라 무릎을 굽혀도 곧게 선 것처럼 보인다.
5. **뛰어오름에 미리 웅크리는 박이 없다.** 로블록스 점프는 누르는 순간 몸이 뜬다.
6. **앉기 자세**
   - 칼을 무릎 위에 가로로 눕혔다. 세우면 얼굴 앞을 지난다.
   - 칼끝이 몸 왼쪽으로 약 2.3 스터드 나온다. 수레 옆자리와 겹칠 수 있다.
   - 다리는 R6 앉기(앞으로 곧게)다.
7. **앞으로 나가는 사건(Step)은 넣지 않았다.**
   - 런지는 Root z 를 최대 0.72 만 보이게 움직인다. HRP 는 제자리다.
   - 실제로 앞으로 밀지는 필드 애니메이터와 전투 돌입 쪽 판단이다.
8. **대기 자세의 Root y 는 +0.12 다.** 다리가 비스듬해 발바닥을 땅(y −3)에 맞추면 몸이 조금 올라간다.

## 7. 필드 애니메이터 만드는 사람이 알 것

- **재생 빠르기**
  - Walk·Run 은 실제 속도 / Speed 로 재생한다.
  - `CombatAnimator:Play`에는 Speed 가 있지만 **`SetBase`(바탕 되풀이)에는 빠르기가 없다.** 바탕 시각을 직접 굴리거나 엔진에 바탕 빠르기를 더해야 한다. 엔진은 고치지 않았다(보고만).
- **상태 → 모션**
  - 멈춤: Idle(+ 가끔 Fidgets)
  - 이동: Walk/Run(바탕)
  - Jumping: Jump(한 번) → Freefall 이면 Fall 바탕
  - Landed: Land(한 번). 달리는 중이면 Land 를 건너뛰거나 짧게 섞는다.
  - Seated: Sit
- **콤보**
  - 입력 창 열림 전에 누른 것은 맡아 두었다가 열림 시각(정박)에 다음 타를 낸다.
  - 닫힘까지 입력이 없으면 콤보가 끝나고, 다음 입력은 다시 1타다.
  - Cancel 전에는 이동 입력을 받지 않는다.
  - `Hit` 사건 → 서버 판정 → 맞으면 전투 돌입.
  - `Stop` → d초 동안 애니메이터 dt = 0(타격 정지).
  - `Trail` → `CombatWeapons:Trail`.
  - 화면 흔들림과 섬광은 없다.
- **버릇**은 적힌 관절(몸통·머리·오른팔·칼)만 덮는다.
  - 물리네는 칼 각을 일부러 −90 → −450 으로 돌린다. 끝 값 −450 은 −90 과 같다.
  - 섞어 나갈 때는 지금처럼 최단 호 slerp 를 쓰면 된다.
- **Motor6D.Transform 은 복제되지 않는다.**
  - 다른 플레이어의 필드 모션을 보이게 하려면 모든 클라이언트가 모든 캐릭터를 직접 굴려야 한다.
  - 아니면 `MotionImport`로 KeyframeSequence 를 만들어 AnimationTrack 으로 튼다. 필드 모션의 되돌리기 점검이 통과하므로 바꿀 수 있다.
- **무기**는 `Carry.Mode == "Hand"`면 전투와 같이 W 모터에 칼을 단다. 뽑기·넣기는 없다.

## 8. 바꾼 파일

| 파일 | 상태 | 내용 |
|---|---|---|
| `src/shared/Combat/FieldMotions/Duelist.luau` | 새 파일 | 생성됨, 236줄, LF |
| `tools/combat/design/duelist_field_gen.py` | 새 파일 | 생성기 |
| `tools/combat/design/duelist_field_check.py` | 새 파일 | 점검 |
| `tools/combat/export_motions.luau` | 고침 | FieldMotions → `<직업>.Field`. 옛 코드의 `_G` 줄에 selene 허용 주석 |
| `tools/combat/preview_motion.py` | 고침 | `Field.*` 이름, `field` 모드, 줄 이름 글씨, `out/field/` 로 저장, 필드 네 방향 칸 넓힘 |
| `tools/combat/render_class.sh` | 고침 | 셋째 인자 `field` |
| `tools/combat/test_motion_import.luau` | 고침 | 필드 모션 되돌리기 고리, 옛 코드 경고 두 줄에 selene 허용 주석 |

손대지 않은 것:
- `CombatWeapons.luau`
- 엔진(MotionMath·CombatRig·CombatAnimator·posecalc)
- `views.sh`·`close.sh`: 바꿀 필요가 없었다. `Field.*` 이름은 자동으로 `out/field/`에 저장된다.
- `Motions/Duelist.luau`·`Fx/Duelist.luau`·`design/duelist_*.py`(전투)
- git·Studio
