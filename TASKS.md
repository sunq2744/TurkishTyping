# TASKS.md — 전체 요구사항 매핑 및 개발 체크리스트 (v1.1)

각 항목은 `PRD.md`의 요구사항 ID(`REQ-*`) 및 `TESTS.md`의 검증 항목과 연결된다. 실제 실행·테스트를 통과한 항목만 `[x]`로 표시한다.

## Phase 1: 조사, 환경 구축 및 설계 문서화
- [x] `TASK-101` (`REQ-ENV-02`, `REQ-ENV-04`): 개발 환경 확인, 외부 저장소(Monkeytype, Keybr 등) 라이선스 및 URL 검증
- [x] `TASK-102` (`REQ-ENV-02`): 프로젝트 전용 Git 저장소 초기화 및 `.venv` 구성, `PySide6-Essentials`/`pytest`/`pytest-qt` 설치
- [x] `TASK-103` (`REQ-ENV-01`~`REQ-DAT-04`): 필수 프로젝트 문서 15종(v1.1 통합 명세) 작성 완료

## Phase 2: 핵심 기반 엔진 및 데이터베이스 개발
- [ ] `TASK-201` (`REQ-KBD-01`, `REQ-KBD-02`): 터키어 전용 대소문자(`i↔İ`, `ı↔I`) 및 NFC 정규화 모듈 (`core/turkish_text.py`)
- [ ] `TASK-202` (`REQ-KBD-01`, `REQ-KBD-03`): 공식 터키어 Q(`layouts/turkish_q.json`) 정의 및 ISO/ANSI 물리 키보드·대체 키 매퍼 (`core/keyboard_engine.py`, `core/input_mapper.py`)
- [ ] `TASK-203` (`REQ-DAT-04`): SQLite WAL 기반 스키마, 버전 마이그레이션, 다중 프로필, 자동/수동 백업 및 포터블 경로 관리 (`database/`)
- [ ] `TASK-204` (`REQ-ENG-01`, `REQ-ENG-02`): 공통 타자 판정 엔진 (정확도/속도 우선, Backspace 교정, 5문자 WPM/CPM, 반응시간·일시정지 분리) (`core/typing_engine.py`)
- [ ] `TASK-205` (`REQ-I18N-01`~`REQ-I18N-04`): 14개 언어 국제화 로더(`ko`, `en`, `tr`, `ar` 우선 정밀 + 10개 언어 완비), 재시작 없는 전환, 아랍어 RTL 처리 (`core/i18n.py`, `locales/`)
- [ ] `TASK-206` (`REQ-UI-02`): 라이트 / 다크 / 친근한 학습 3종 테마 시스템 (`ui/themes/theme_manager.py`)

## Phase 3: 사전 데이터, 커리큘럼, 출제 시스템 개발
- [ ] `TASK-301` (`REQ-LRN-03`, `REQ-LRN-05`): 검증된 터키어 단어 시드(기본열 전용, 윗열 전용, 기본+윗열, 아랫열 고비중, 전체열, 고유문자, 외래어 q/w/x 보완 + 영/한 뜻) 및 문장/문단 시드 자동 계산·적재 (`dictionaries/`, `scripts/build_dictionary.py`)
- [ ] `TASK-302` (`REQ-LRN-03`, `REQ-LRN-06`): 자리별/길이별/빈도별/사용자 지정 키/제외 단어 필터 출제기 및 조건 부족 시 4대 대안 안내 (`core/lesson_generator.py`)
- [ ] `TASK-303` (`REQ-LRN-01`): 14단계 추천 단계별 학습 커리큘럼 엔진 및 마지막 위치 이어하기 (`core/curriculum_engine.py`)
- [ ] `TASK-304` (`REQ-LRN-05`): `.txt` 파일 불러오기(`UTF-8` 및 `Windows-1254` 지원) 및 직접 붙여넣기 연습

## Phase 4: 취약 자리 분석, 숙련도 색상, 적응형 학습 및 대시보드
- [ ] `TASK-401` (`REQ-ENG-03`, `REQ-ENG-04`): 문자별 정확도/반응시간(평균·중앙값), 혼동 쌍(`ı↔i` 등), 바이그램 지연, 7단계 숙련도, 표본 부족 보호, 일일 자동 진단, 자리별 졸업 엔진 (`core/error_analyzer.py`, `core/reaction_analyzer.py`, `core/mastery_engine.py`)
- [ ] `TASK-402` (`REQ-ENG-03`): 취약 60% : 일반 30% : 숙련 10% 적응형 가중치 출제 및 오타 즉시 반복 부스트 (`core/adaptive_learning.py`)
- [ ] `TASK-403` (`REQ-UI-03`~`REQ-UI-05`): `QPainter` 가상 키보드 위젯 (4단계 우선순위, 활성 미학습 vs 비활성 흐림 분리, 5종 표시 모드, 4수준 블라인드 모드, 키 클릭 선택) (`ui/widgets/keyboard_widget.py`)
- [ ] `TASK-404` (`REQ-DAT-01`): 학습 진척도 및 전체 키보드 숙련도 대시보드, 키 클릭 상세 분석 다이얼로그(집중 연습 직행), 보기/기간 필터, `QPainter` 성장 차트 (`ui/screens/analytics_screen.py`, `ui/widgets/charts_widget.py`)

## Phase 5: 미니멀 2D 타자 게임 5종 개발
- [ ] `TASK-501` (`REQ-GAM-02`): 공통 게임 엔진 (단어 공급기 공유, 첫 글자 타겟 락온, 동일 첫 글자 우선순위, 길이 비례 공정 시간, 번역 원클릭 토글, 조건별 최고 기록, 일반 숙련도 통합 반영) (`games/game_engine.py`)
- [ ] `TASK-502` (`REQ-GAM-01`): ① 낙하 타자 (제한 시간·속도 적응) (`games/falling_letters.py`)
- [ ] `TASK-503` (`REQ-GAM-01`): ② 우주 슈팅 (연속 입력·콤보 유지) (`games/space_shooter.py`)
- [ ] `TASK-504` (`REQ-GAM-01`): ③ 풍선 터뜨리기 (정확도 중심·오타 시 완만한 확대) (`games/balloon_pop.py`)
- [ ] `TASK-505` (`REQ-GAM-01`): ④ 타자 레이싱 (지속 페이스·과거 최고 기록 고스트 경쟁) (`games/typing_race.py`)
- [ ] `TASK-506` (`REQ-GAM-01`): ⑤ 두더지 잡기 (목표 인식·입력 반응시간 측정) (`games/whack_a_mole.py`)

## Phase 6: 화면 통합 및 사용자 편의 기능
- [ ] `TASK-601` (`REQ-UI-01`, `REQ-LRN-02`, `REQ-LRN-04`): 온보딩, 메인 홈, 추천 학습 화면, 자유 연습(기본 3요소 + 고급 접기 + 프리셋), 타자 검정 화면, 원클릭 단어 뜻 전환(`끔/EN/KO/EN+KO`)
- [ ] `TASK-602` (`REQ-LRN-06`): 개인 단어장 (즐겨찾기, 최근/오타 단어, 사용자 단어 추가·중복 감지, **프로필별 제외 단어 관리 및 결과 화면 즉시 제외**, CSV 가져오기/내보내기) (`ui/screens/wordbook_screen.py`)
- [ ] `TASK-603` (`REQ-DAT-02`, `REQ-DAT-03`): 절차적 합성 타건음(4테마)/효과음 매니저, 일일 목표·스트릭·업적, 전체화면(`F11`), 창 전환 자동 일시정지, CSV 통계 내보내기

## Phase 7: 필수 테스트 검증 및 패키징 지원
- [ ] `TASK-701` (`TESTS.md` 전 항목): `pytest` 및 `pytest-qt` 자동화 테스트 스위트 작성·통과 검증 (터키어 문자, 필터, 아랫열 비중, 숙련도, RTL, 마이그레이션, 강제 종료 복구, 인코딩 등)
- [ ] `TASK-702` (`REQ-ENV-03`): 실제 GUI 실행 검증, 포터블 실행 스크립트/빌드 스크립트(`scripts/build_release.py`) 및 한국어 초보자 설명서 완성
