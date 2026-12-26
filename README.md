<p align="center">
  <img src="assets/leelab-mark.png" alt="LeeLab" width="146">
</p>

# LeeLab

개인 프로젝트의 마지막 리뷰에서 [Kyungbin’s Lab](https://dlrudqls99.github.io/)의 관련 실험을 최대 한 건 보여준다. Python 3.10+와 Git만 사용한다.

## 사용

저장소 루트에서 처음 한 번, 또는 Lab에 글을 게시한 뒤 실행한다.

```sh
python3 harness.py upgrade
```

이 프로젝트에서는 Codex용 [lab-recall](.agents/skills/lab-recall/SKILL.md)을 사용한다. SessionStart Hook이 허용된 프로젝트에만 짧은 사용 조건을 전달한다. 다른 에이전트에서도 같은 CLI를 사용할 수 있다.

```sh
printf 'request_id' | python3 harness.py review
git diff HEAD -- src/ | python3 harness.py review
python3 -m unittest -v
```

첫 커밋 전이거나 새 파일이면 `git diff HEAD` 대신 `git diff --no-index /dev/null harness.py`를 사용한다. 차이가 있으면 Git의 종료 코드는 1이다.

## 동작과 한계

- upgrade만 공개 GitHub 저장소를 읽는다. CLI와 설치된 플러그인이 공유하는 ~/.cache/personal-living-harness/lab.git에는 Git 원본과 검색용 recall.json이 있다. 원본에는 미게시 파일도 있으나 published: false인 글은 검색에서 제외한다. 글의 코드나 명령은 실행하지 않는다.
- 현재 Lab의 한 줄 태그 배열과 제목, 설명, Problem & goal, 본문 코드 블록의 식별자에서 검색어를 뽑는다. 매번 새로 만들어 삭제와 비공개 전환도 반영한다. 기존 인덱스는 새 인덱스 생성 후 교체한다.
- review는 표준 입력으로 받은 Git diff의 추가 줄 또는 일반 텍스트를 로컬에서 비교한다. 입력은 저장하거나 전송하지 않는다. 태그나 복합 식별자 하나 또는 일반 단어 두 개가 일치하면 일치 수에 태그·복합 식별자 가점을 더해 한 건을 고른다.
- 결과는 검토용 근거다. 실험 결과와 교훈, 한계는 각각 300자 이내로 줄인다. 일치하지 않으면 SKIP한다. 한국어와 영어 사이의 의미 추론이나 주문 API의 잠재적 위험 감지는 보장하지 않는다.
- .codex-plugin은 로컬 패키지용 설정이다. 자동 활성화에는 플러그인 설치와 Hook 신뢰가 필요하다. 개인 프로젝트에서만 사용한다.

## Codex 로컬 설치

GitHub에서 비공개 저장소를 복제한 뒤 루트에서 최초 한 번 실행한다.

```sh
mkdir -p ~/.config/personal-living-harness
touch ~/.config/personal-living-harness/projects
if ! grep -Fxq 'github:dlrudqls99' ~/.config/personal-living-harness/projects; then
  printf '\ngithub:dlrudqls99\n' >> ~/.config/personal-living-harness/projects
fi
codex plugin marketplace add "$PWD"
codex plugin add personal-living-harness@kyungbin-lab
python3 harness.py upgrade
```

설치 후 새 세션에서 사용한다. 플러그인은 설치 시점의 코드 사본을 사용한다. Lab 글만 바뀌면 원본 저장소에서 upgrade를 한 번 실행하면 된다.

## 자동 호출 범위

Codex에서 설치한 플러그인의 SessionStart Hook을 검토하고 신뢰한 후 새 세션을 연다. 프로젝트별 AGENTS.md 설정은 필요 없다. 허용 범위는 로컬 파일 `~/.config/personal-living-harness/projects`에 한 줄씩 지정한다.

- 원격이 없는 로컬 저장소를 허용하려면 저장소 루트의 절대 경로를 등록한다.
- `github:dlrudqls99`는 로컬 Git의 모든 fetch와 push URL이 해당 GitHub 계정에 속할 때만 허용한다. HTTPS, git@github.com: 및 ssh://git@github.com/ 형식을 지원한다.
- 저장소가 아니거나, 설정이 없거나, 회사 등 다른 소유자의 원격이 하나라도 있으면 건너뛴다. GitHub API로 소유권이나 코드의 출처를 확인하지는 않는다.

Hook은 시작 시 로컬 Git 메타데이터만 확인한다. 허용된 저장소에서는 쓰기, 재시도, 수집, 인덱싱 변경의 리뷰나 최종 점검에만 검색을 한 번 요청한다. 실제 호출은 모델이 선택한다. review도 현재 저장소의 범위를 다시 확인하고 허용되지 않으면 입력을 읽기 전에 SKIP한다.
