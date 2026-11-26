# TASKS.md — 전체 요구사항 매핑 및 개발 체크리스트 (v1.2)

각 항목은 `PRD.md`의 요구사항 ID(`REQ-*`) 및 `TESTS.md`의 검증 항목과 연결된다. 실제 실행·테스트를 통과한 항목만 `[x]`로 표시하며, 장기 확장 과제 및 타 OS 실기 검증은 정직하게 미완료(`[ ]`)로 추적한다.

## Phase 1: 조사, 환경 구축 및 설계 문서화
- [x] `TASK-101` (`REQ-ENV-02`, `REQ-ENV-04`): 개발 환경 확인, 외부 저장소(Monkeytype, Keybr 등) 라이선스 및 URL 검증 (`savasy/TurkishWordFreq` 라이선스 미명시 확인 및 배제)
- [x] `TASK-102` (`REQ-ENV-02`): 프로젝트 전용 Git 저장소 초기화 및 `.venv` 구성, `PySide6-Essentials 6.12.0`/`pytest 9.2.0`/`pytest-qt 4.5.0` 설치
- [x] `TASK-103` (`REQ-ENV-01`~`REQ-DAT-04`): 필수 프로젝트 문서 15종(v1.1 통합 명세) 작성 완료

## Phase 2: 핵심 기반 엔진 및 데이터베이스 개발
- [x] `TASK-201` (`REQ-KBD-01`, `REQ-KBD-02`): 터키어 전용 대소문자(`i↔İ`, `ı↔I`) 및 NFC 정규화 모듈 (`core/turkish_text.py`) — `TC-01`, `TC-02` 통과
- [x] `TASK-202` (`REQ-KBD-01`, `REQ-KBD-03`): 공식 터키어 Q(`layouts/turkish_q.json`) 정의 및 ISO/ANSI 물리 키보드·대체 키 매퍼 (`core/keyboard_engine.py`, `core/input_mapper.py`) — `TC-03`, `TC-04` 통과
- [x] `TASK-203` (`REQ-DAT-04`): SQLite WAL 기반 스키마, 버전 마이그레이션(v1→v2), 다중 프로필, 자동/수동 백업 및 포터블 경로 관리 (`database/`) — `TC-17`~`TC-21` 통과
- [x] `TASK-204` (`REQ-ENG-01`, `REQ-ENG-02`): 공통 타자 판정 엔진 (정확도/속도 우선, Backspace 교정, 5문자 WPM/CPM, 반응시간·일시정지 분리) (`core/typing_engine.py`) — `TC-12`, `TC-13` 통과
- [x] `TASK-205` (`REQ-I18N-01`~`REQ-I18N-04`): 14개 언어 국제화 로더(`ko`, `en`, `tr`, `ar` 우선 정밀 + 10개 언어 카탈로그), 재시작 없는 전환, 아랍어 RTL 처리 (`core/i18n.py`, `locales/`) — `TC-26` 통과
- [x] `TASK-206` (`REQ-UI-02`): 라이트 / 다크 / 친근한 학습 3종 테마 시스템 (`ui/themes/theme_manager.py`) — `TC-26` 통과

## Phase 3: 사전 데이터, 커리큘럼, 출제 시스템 개발
- [x] `TASK-301` (`REQ-LRN-03`, `REQ-LRN-05`): 초기 검증 터키어 단어 시드(306단어) 및 문장/문단 시드(15건) 자동 계산·적재 (`dictionaries/`, `scripts/build_dictionary.py`) — `TC-05`~`TC-08` 통과
- [x] `TASK-301B` (`REQ-LRN-03`, `REQ-LRN-05` 대규모 코퍼스 확장): 검증된 라이선스 코퍼스(`Kaikki/Wiktionary` CC BY-SA 4.0, `wordfreq` Apache-2.0/CC BY-SA 4.0, `Tatoeba` CC BY 2.0 FR) 기반 **총 54,306단어**(영어 뜻 22,432건, 한국어 뜻 9,278건 — 직접 매핑 2,717 + 단일어 품사일치 정렬 6,561, 허위 번역 0건) 및 **총 3,975문장·문단**(단문 2,408, 장문 1,204, 문단 363; 영어 번역 3,883건, 한국어 번역 2,494건) 구축·검증 완료 (`scripts/build_expanded_corpus.py`, `dictionaries/corpus_manifest.json`) — `TC-28`~`TC-32` 통과
- [x] `TASK-302` (`REQ-LRN-03`, `REQ-LRN-06`): 자리별/길이별/빈도별/사용자 지정 키/제외 단어 필터 출제기 및 조건 부족 시 4대 대안 안내 (`core/lesson_generator.py`) — `TC-09`~`TC-11` 통과
- [x] `TASK-303` (`REQ-LRN-01`): 14단계 추천 단계별 학습 커리큘럼 엔진 및 마지막 위치 이어하기 (`core/curriculum_engine.py`)
- [x] `TASK-304` (`REQ-LRN-05`): `.txt` 파일 불러오기(`UTF-8` 및 `Windows-1254` 지원) 및 직접 붙여넣기 연습 — `TC-20` 통과

## Phase 4: 취약 자리 분석, 숙련도 색상, 적응형 학습 및 대시보드
- [x] `TASK-401` (`REQ-ENG-03`, `REQ-ENG-04`): 문자별 정확도/반응시간(평균·중앙값), 혼동 쌍(`ı↔i` 등), 바이그램 지연, 7단계 숙련도, 표본 부족 보호($N<15$), 일일 자동 진단, 자리별 졸업 엔진 (`core/error_analyzer.py`, `core/reaction_analyzer.py`, `core/mastery_engine.py`) — `TC-14`, `TC-15` 통과
- [x] `TASK-402` (`REQ-ENG-03`): 취약 60% : 일반 30% : 숙련 10% 적응형 가중치 출제 및 오타 즉시 반복 부스트 (`core/adaptive_learning.py`) — `TC-15` 통과
- [x] `TASK-403` (`REQ-UI-03`~`REQ-UI-05`): `QPainter` 가상 키보드 위젯 (4단계 우선순위, 활성 미학습 vs 비활성 흐림 분리, 5종 표시 모드, 4수준 블라인드 모드, 키 클릭 선택) (`ui/widgets/keyboard_widget.py`) — `TC-22` 통과
- [x] `TASK-404` (`REQ-DAT-01`): 학습 진척도 및 전체 키보드 숙련도 대시보드, 키 클릭 상세 분석 다이얼로그(집중 연습 직행), 보기/기간 필터, `QPainter` 경량 성장·혼동 차트 (`ui/screens/analytics_screen.py`, `ui/widgets/charts_widget.py`) — `TC-23` 통과

## Phase 5: 미니멀 2D 타자 게임 5종 개발
- [x] `TASK-501` (`REQ-GAM-02`): 공통 게임 엔진 (단어 공급기 공유, 첫 글자 타겟 락온, 동일 첫 글자 우선순위, 길이 비례 공정 시간, 번역 원클릭 토글, 조건별 최고 기록, 일반 숙련도 통합 반영) (`games/game_engine.py`) — `TC-16`, `TC-25` 통과
- [x] `TASK-502` (`REQ-GAM-01`): ① 낙하 타자 (제한 시간·속도 적응) (`games/falling_letters.py`) — `TC-25` 통과
- [x] `TASK-503` (`REQ-GAM-01`): ② 우주 슈팅 (연속 입력·콤보 유지) (`games/space_shooter.py`) — `TC-25` 통과
- [x] `TASK-504` (`REQ-GAM-01`): ③ 풍선 터뜨리기 (정확도 중심·오타 시 완만한 확대 상한 1.40x) (`games/balloon_pop.py`) — `TC-25` 통과
- [x] `TASK-505` (`REQ-GAM-01`): ④ 타자 레이싱 (지속 페이스·과거 최고 기록 고스트 경쟁) (`games/typing_race.py`) — `TC-25` 통과
- [x] `TASK-506` (`REQ-GAM-01`): ⑤ 두더지 잡기 (목표 인식·입력 반응시간 측정) (`games/whack_a_mole.py`) — `TC-16`, `TC-25` 통과

## Phase 6: 화면 통합 및 사용자 편의 기능
- [x] `TASK-601` (`REQ-UI-01`, `REQ-LRN-02`, `REQ-LRN-04`): 온보딩, 메인 홈, 추천 학습 화면, 자유 연습(기본 3요소 + 고급 접기 + 프리셋), 타자 검정 화면, 원클릭 단어 뜻 전환(`끔/EN/KO/EN+KO`)
- [x] `TASK-602` (`REQ-LRN-06`): 개인 단어장 (즐겨찾기, 최근/오타 단어, 사용자 단어 추가·중복 감지, **프로필별 제외 단어 관리 및 결과 화면 즉시 제외**, CSV 가져오기/내보내기) (`ui/screens/wordbook_and_settings.py`) — `TC-11`, `TC-20` 통과
- [x] `TASK-603` (`REQ-DAT-02`, `REQ-DAT-03`): 절차적 합성 타건음(4테마)/효과음 매니저, 일일 목표·스트릭·업적, 전체화면(`F11`), 창 전환 자동 일시정지, CSV 통계 내보내기 — `TC-24`, `TC-27` 통과
- [x] `TASK-604` (`REQ-I18N-01`, `REQ-V12-01` 14개 국어 전체 완결): 14개 지원 언어(`ko, tr, en, de, fr, es, it, pt, ru, ar, zh-CN, zh-TW, ja, nl`) 전체 419개 UI 번역 키 100% 네이티브 번역 완료, 하드코딩 문자열 제거 및 전 화면 `retranslate_ui()` 실시간 반영 — `TC-34`, `TC-41` 통과

## Phase 7: 필수 테스트 검증 및 배포 패키징
- [x] `TASK-701` (`TESTS.md` TC-01~TC-42 전 항목): `pytest` 및 `pytest-qt` 자동화 테스트 전원 통과 및 Windows 11 실제 GUI 실행 확인 (`LIVE_GUI_EXIT_CODE=0`)
- [x] `TASK-702` (`REQ-ENV-03`): 원클릭 실행 배치(`run_trainer.bat`), LGPLv3 준수 `--onedir` 빌드 스크립트(`scripts/build_release.py`) 및 한국어 사용자 안내서(`README.md`) 작성
- [ ] `TASK-703` (`REQ-ENV-03` 크로스플랫폼 및 설치파일 실기 검증): PyInstaller 실바이너리 패키징/인스톨러 생성 및 Windows 10, Linux x86-64, Linux ARM64(Raspberry Pi/Orange Pi) 실기 테스트

## Phase 8: v1.2 UI/UX 및 실사용 안정성 전면 개선 (`REQ-V12-01`~`REQ-V12-07`)
- [x] `TASK-801` (`REQ-V12-01`): 14개 다국어 전수 점검, `I18nManager.t()` 위치 전용 인자 수정(`{key}` 충돌 해결), 전 화면/다이얼로그/차트 `retranslate_ui()` 도입 및 번역 누락·플레이스홀더 자동 검증 (`TC-34`, `TC-41`)
- [x] `TASK-802` (`REQ-V12-02`): 전 화면 반응형 레이아웃(`QScrollArea`, 폭 기반 그리드 재배치, 적응형 `QComboBox` 팝업 너비, 굵은 글꼴 폭 반영 사이드바, 창 크기·위치 저장) 및 6종 해상도 검증 (`TC-40`)
- [x] `TASK-803` (`REQ-V12-03`): 시선 고정형 자리 연습(`GazeKeyDrillWidget`, 중앙 고정 대문자 카드 + `125ms` 슬라이드 애니메이션 + 입력 엔진 완전 분리), 반투명 양손·손가락 벡터 가이드(`KeyboardWidget`), 스마트 `Space`/`Ctrl+R` 단축키 (`TC-40`, `TC-42`)
- [x] `TASK-804` (`REQ-V12-04`): 가중치 셔플백(`sample_balanced_key_sequence`) 기반 균형 자리 연습 알고리즘 적용 (`EEEE JJJJ` 폐지, 연속 동일 문자 금지, 전 키 균형 출제 + 취약 문자 비연속 가중치, `same_key_repeat` 선택 분리) (`TC-35`, `TC-36`)
- [x] `TASK-805` (`REQ-V12-05`): 5종 게임 전체 일시 정지 오버레이 메뉴(`Esc`/버튼/창 전환 자동 정지, `계속하기 · 다시 시작 · 게임 설정 · 종료`, 선택적 재개 카운트다운) 및 일시정지 중 타이머·목표물·반응시간 완전 동결 (`TC-37`, `TC-42`)
- [x] `TASK-806` (`REQ-V12-06`): 로컬 사용자 프로필 관리(사이드바 원클릭 전환·추가·이름 변경·개별 사용자 JSON 백업·확인 후 삭제) 및 물리 키보드 설정 마법사(좌우 Shift + `ISO 0x56 < > |` 추가 키 유무 명시 확인 + OS 입력기 자동 감지) (`TC-38`, `TC-39`)
- [x] `TASK-807` (`REQ-V12-07`): 라이트(`light`) / 고대비 다크(`dark`) 2종 테마 통합 및 기존 `friendly` 설정 자동 마이그레이션 (`TC-38`, `TC-42`)
