---
title: "시간 복잡도 학습과 정올 문제 풀이 총정리"
date: 2026-12-03 00:00:00 +0900
category_slug: development
description: "시간 복잡도와 점근 표기법부터 펜윅 트리까지, 개념 정리와 정올 8개 문제 풀이를 학습 순서대로 모았다. 각 글의 요약과 원문 링크를 함께 확인할 수 있다."
tags: ["Algorithm", "Time Complexity", "Python", "정올"]
sample: false
post_embeds: true
reading_sections:
  - title: "시간 복잡도 분석의 기초"
    id: complexity-foundations
    posts:
      - time-complexity-asymptotic-notation
      - recursion-amortized-analysis
  - title: "정올 문제에 적용한 복잡도 개선"
    id: jungol-practice
    posts:
      - prefix-sum-jungol-3135-1836
      - sorting-two-pointer-jungol-2306
      - monotonic-stack-jungol-1809-1214
      - binary-search-lis-jungol-4529-1257
      - fenwick-tree-jungol-3297
---

시간 복잡도의 정의와 점근 표기법을 공부하고, 정올 문제에서 단순한 풀이를 더 낮은 복잡도의 풀이로 개선한 과정을 모았다. 개념 정리부터 실제 제출 결과까지 이어서 읽을 수 있도록 각 게시글의 요약과 원문 링크를 함께 정리하였다.

먼저 연산 횟수와 성장률을 분석하는 방법을 살펴본 뒤, 누적 합 → 정렬과 투 포인터 → 단조 스택 → 이분 탐색과 LIS → 펜윅 트리 순서로 문제 풀이를 진행했다. 각 문제의 단순 풀이, 개선한 코드, 시간 복잡도 분석과 채점 화면은 해당 글에서 확인할 수 있다.

{% for section in page.reading_sections %}
<h2 id="{{ section.id }}">{{ section.title | escape }}</h2>
<div class="post-embed-list">
{% for post_slug in section.posts %}
{% assign linked_post = site.posts | where: 'slug', post_slug | first %}
{% if linked_post %}
{% include post-embed.html post=linked_post %}
{% endif %}
{% endfor %}
</div>
{% endfor %}
