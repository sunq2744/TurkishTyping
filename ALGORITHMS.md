# ALGORITHMS.md — 타자 판정, 숙련도 분석 및 적응형 출제 알고리즘 (v1.1)

## 1. 터키어 대소문자 및 정규화 알고리즘 (`core/turkish_text.py`)

표준 영어 ASCII/유니코드 매핑은 `I.lower() -> i`, `i.upper() -> I`를 반환하므로 터키어에서 치명적 오판을 유발한다. 반드시 다음 명시적 변환표를 먼저 적용한 뒤 NFC 정규화(`unicodedata.normalize('NFC', s)`)를 수행한다.

- `tr_upper(text)`: `'i' → 'İ'`, `'ı' → 'I'`, `'ç' → 'Ç'`, `'ğ' → 'Ğ'`, `'ö' → 'Ö'`, `'ş' → 'Ş'`, `'ü' → 'Ü'`, 그 외 `char.upper()`
- `tr_lower(text)`: `'İ' → 'i'`, `'I' → 'ı'`, `'Ç' → 'ç'`, `'Ğ' → 'ğ'`, `'Ö' → 'ö'`, `'Ş' → 'ş'`, `'Ü' → 'ü'`, 그 외 `char.lower()`

## 2. 표준 타자 지표 계산식 (`core/typing_engine.py`)

- **유효 연습 시간 ($T_{\text{active}}$)**: 첫 키 입력(또는 타이머 시작)부터 종료까지의 경과 시간에서 일시 정지 및 창 비활성 시간($T_{\text{paused}}$)을 차감한 순수 활성 시간(초).
- **표준 WPM (5문자 1단어 기준)**:
  $$\text{WPM} = \frac{C_{\text{correct}} / 5}{T_{\text{active}} / 60}$$
  여기서 $C_{\text{correct}}$는 정확히 입력된 문자 수이다.
- **CPM (분당 타수)**:
  $$\text{CPM} = \frac{C_{\text{correct}}}{T_{\text{active}} / 60}$$
- **첫 시도 정확도 (`first_accuracy`)**: 각 목표 인덱스 최초 입력 시 정답인 비율 ($\text{FirstHitCorrect} / \text{AttemptedPositions} \times 100$).
- **최종 정확도 (`final_accuracy`)**: Backspace 교정을 반영한 최종 제출 문자열 일치율.
- **반응 시간 상한 클리핑**: 연속 타자 간격(IKI) 측정 시 `5,000ms`를 초과하는 비정상 공백은 유휴 공백으로 간주하여 문자 평균/중앙 반응시간 표본에서 제외한다(중앙값 `median`을 병행 산출하여 이상치 영향 최소화). 게임의 **목표 등장 후 첫 타건 반응 시간**(`target_reaction_ms`)은 연속 입력 간격(`iki_ms`)과 별도 필드로 분리 기록한다.

## 3. 장기 숙련도 점수 및 7단계 분류 (`core/mastery_engine.py`)

1. **최소 표본 보호**: 문자 총 시도 횟수 $N < 15$인 경우 오타 여부와 무관하게 무조건 `unlearned` (미학습/표본 부족, 회색) 상태를 유지한다.
2. **숙련도 점수 ($S \in [0, 100]$)**: $N \ge 15$일 때 최근 가중 정확도 $A \in [0, 1]$와 중앙 반응시간 $M$ (ms, 기준 빠른 속도 $180\text{ms}$, 느린 기준 $650\text{ms}$)을 결합한다:
   $$S_{\text{acc}} = \max(0, \min(100, (A - 0.75) / 0.25 \times 100))$$
   $$S_{\text{spd}} = \max(0, \min(100, (650 - M) / (650 - 180) \times 100))$$
   $$S = 0.70 \times S_{\text{acc}} + 0.30 \times S_{\text{spd}}$$
3. **7단계 매핑**:
   - $N < 15$: `unlearned`
   - $S < 30$ 또는 $A < 0.85$: `very_weak`
   - $30 \le S < 48$: `weak`
   - $48 \le S < 62$: `improving`
   - $62 \le S < 78$: `normal`
   - $78 \le S < 90$: `proficient`
   - $S \ge 90$ 및 $A \ge 0.98$ 및 $N \ge 30$: `mastered`
4. **장기 미연습 재평가**: 마지막 연습일로부터 14일 이상 경과한 키는 일일 자동 진단에서 `재점검 권장` 대상으로 플래그한다.

## 4. 적응형 출제 및 아랫열 비중 알고리즘 (`core/adaptive_learning.py`, `core/lesson_generator.py`)

- **버킷 가중치 샘플링**: 활성 범위 내 문자들을 `취약(very_weak, weak)` / `일반(unlearned, improving, normal)` / `숙련(proficient, mastered)` 3개 버킷으로 나누고 기본 비율 **60% : 30% : 10%**(사용자 설정 가능)로 목표 문자를 추출한다. 특정 비어 있는 버킷의 가중치는 나머지 버킷에 비례 재분배한다.
- **다양성 보호 캡**: 단일 문자가 전체 출제 시퀀스의 `35%`를 초과하지 않도록 상한을 두어 같은 글자만 무한 반복되는 현상을 방지한다.
- **오타 즉시 반복 큐**: 직전 세션에서 오타가 발생한 문자는 다음 생성 라운드 가중치에 `1.8x` 단기 부스트를 부여한다.
- **아랫열 집중 단어 비중 계산**:
  $$\text{bottom\_ratio}(w) = \frac{\sum_{c \in w} \mathbb{I}(tr\_lower(c) \in \{z,x,c,v,b,n,m,\ddot{o},\c{c}\})}{\text{len}(w)}$$
  기본 임계값 `0.50` 이상인 실제 단어만 필터링하며, 특정 아랫열 글자(예: `n`, `m`만 편중) 쏠림을 막기 위해 단어 내 희소 아랫열 문자(`ç`, `ö`, `z`, `v`, `b`, `c`) 포함 단어에 균등 커버리지 보너스를 부여한다.
