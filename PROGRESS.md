# PROGRESS.md — 실제 개발 진행 상태 및 세션 인계 기록

- **최종 갱신 시각**: 2026-11-26
- **현재 명세 버전**: v1.1
- **현재 검증 환경**: Windows 11 IoT Enterprise LTSC 24H2 (x86_64), Python 3.12.9 (`.venv`), `PySide6-Essentials 6.12.0`, `pytest 9.2.0`, `pytest-qt 4.5.0`

---

## 1. 완료된 작업 요약

1. **환경 구축 및 라이선스 검증**:
   - `C:\Users\SunQ\Desktop\TurkishTyping` 독립 Git 저장소(`main`) 및 `.venv` 구성 완료.
   - 참고 프로젝트 5종(Monkeytype, Keybr, Klavaro, KTouch, TuxType)의 GPL 라이선스 확인 → 소스코드 무복사 클린룸 독립 구현.
   - `savasy/TurkishWordFreq` 저장소에 명시적 라이선스가 없음을 API로 확인하여 직접 데이터 사용 대상에서 배제.
   - `PySide6-Essentials` 단독 설치 및 `QPainter` 직접 렌더링으로 `NumPy`/`PyQtGraph` 의존성 완전 제거.
2. **핵심 도메인·데이터베이스·사전 시드 구현**:
   - 터키어 `i↔İ`, `ı↔I` 전용 변환(`core/turkish_text.py`), `KBDTUQ` ISO/ANSI 배열 및 ANSI `< > |` 대체 매핑(`layouts/turkish_q.json`, `core/keyboard_engine.py`, `core/input_mapper.py`).
   - SQLite WAL 모드, 스키마 v1→v2 자동 마이그레이션, 다중 프로필, 자동/수동 백업·복원, 포터블 모드(`database/`).
   - 초기 검증 완료 사전 시드: **총 306개 실제 터키어 단어**(영어·한국어 뜻 306건 모두 완비, 기본열 전용 46개, 윗열 전용 20개, 기본+윗열 153개, 아랫열 비중 ≥50% 45개, q/w/x 외래어 8개) 및 **15개 문장·문단**(영·한 번역 완비).
3. **GUI, 14개 다국어, 3종 테마, 5종 미니멀 게임 통합**:
   - 온보딩, 메인 홈(일일 목표·스트릭·일일 자동 진단·이어하기), 14단계 추천 학습, 자유 연습(기본 3설정 + 접이식 고급 설정 + 키 클릭 범위 + 프리셋 + TXT 로더 + 부족 대안 4종), 타자 검정, 전체 키보드 숙련도 대시보드(키 클릭 상세 모달 + 집중 연습 직행), 개인 단어장(**프로필별 제외 단어 관리** 및 결과 화면 즉시 제외 포함), 환경 설정 통합.
   - 5종 미니멀 2D 게임(낙하 타자, 우주 슈팅, 풍선 터뜨리기, 타자 레이싱 고스트 경쟁, 두더지 잡기 반응속도) 구현 및 숙련도 통합 연동.
4. **실제 실행한 테스트 및 결과**:
   - `.\.venv\Scripts\pytest.exe -v`: **총 22개 자동화 테스트 전원 통과 (`22 passed in 3.16s`)** — `TESTS.md`의 `TC-01`~`TC-27` 전체 커버.
   - `.\.venv\Scripts\python.exe main.py --skip-onboarding --smoke-exit-ms 700`: **실제 Windows 11 GUI 기동 및 정상 종료 확인 (`LIVE_GUI_EXIT_CODE=0`)**.

---

## 2. 발견 및 해결한 이슈

- Git 초기 커밋 시 `.venv` 디렉터리가 인덱스에 포함되었던 문제를 즉시 감지하여 `git rm -r --cached .venv` 및 `.gitignore` 보강으로 해결.
- `ui/screens/analytics_screen.py` 내 중첩 f-string 따옴표 구문 오류를 `pytest` 수집 단계에서 확인 후 즉시 분리 수정하여 전 테스트 통과 확인.

---

## 3. 미완료 후속 확장 과제 (다음 세션 인계 안내)

1. **대규모 사전 코퍼스 확장 (`TASK-301B`)**: 현재 초기 검증용 306단어·15문장으로 전체 필터·출제·번역 파이프라인 검증을 마쳤으므로, 다음 단계에서 `Kaikki/Wiktionary`(CC BY-SA 4.0) 및 `Tatoeba`(CC BY 2.0 FR) 정제 스크립트를 추가해 5,000개 → 50,000+ 단어 규모로 확장(출처 및 라이선스 분리 태깅 유지).
2. **다국어 세부 문구 확장 (`TASK-604`)**: 1차 우선 언어(`ko`, `en`, `tr`, `ar`) 외 나머지 10개 언어의 세부 설정·안내 문구 번역 보강.
3. **설치형/포터블 패키징 빌드 및 타 OS 실기 검증 (`TASK-703`)**: `PyInstaller` 설치 후 `scripts/build_release.py`로 Windows `--onedir` 포터블 패키지 생성 테스트 및 Windows 10 / Linux x86-64 / Linux ARM64 실기 환경 검증.

---

## 4. 플랫폼별 실제 검증 상태

| 플랫폼 | 상태 | 비고 |
| :--- | :--- | :--- |
| **Windows 11 x86-64** | **검증 완료** | `pytest` 22건 통과 및 실제 GUI 창 실행·종료 검증 완료 |
| **Windows 10 x86-64** | 미실행 (호환 API 준수) | 실기 환경 테스트 전까지 검증 완료로 표시하지 않음 |
| **Linux x86-64** | 미실행 (호환 설계 반영) | 실기 환경 테스트 필요 |
| **Linux ARM64 (SBC)** | 미실행 (호환 설계 반영) | `NumPy`/`PyQtGraph` 배제로 경량 호환성 확보, 실기 검증 필요 |
