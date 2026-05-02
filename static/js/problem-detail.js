document.addEventListener('DOMContentLoaded', () => {
  const stageLinks = document.querySelectorAll('.sidebar ul li a');
  const flagInput = document.getElementById('flag-input');
  const submitBtn = document.querySelector('.flag-input-group button');
  const resultMessage = document.getElementById('result-message');
  const solvedSet = new Set(solvedStages);

  // ✅ 사이드바 단계 링크 처리 (이전 단계는 허용, 다음 단계만 제한)
  stageLinks.forEach(link => {
    const stage = parseInt(link.dataset.stage, 10);
    const problemId = link.dataset.problemId;

    if (!solvedSet.has(stage - 1) && stage !== 1) {
      link.parentElement.classList.add('locked');
      link.style.opacity = '0.4';
      link.addEventListener('click', e => {
        e.preventDefault();
        alert(`❌ ${stage}단계는 아직 열 수 없습니다.`);
      });
    } else {
      link.addEventListener('click', e => {
        e.preventDefault();
        window.location.href = `/problem/${problemId}`;
      });
    }
  });

  // ✅ 플래그 제출 처리
  if (submitBtn) {
    submitBtn.addEventListener('click', e => {
      e.preventDefault();
      const userFlag = flagInput.value.trim();

      // 💡 서버에서 내려준 correctFlag도 공백 제거
      if (userFlag === correctFlag.trim()) {
        fetch("/api/solve", {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({ problem_id: currentProblemId })
        })
        .then(res => res.json())
        .then(data => {
          if (data.status === "ok") {
            alert("🎉 문제를 풀었습니다!");

            const currentLink = document.querySelector(`.sidebar a[data-stage="${currentStage}"]`);
            if (currentLink) currentLink.classList.add("solved");

            const nextStage = currentStage + 1;
            const nextLink = document.querySelector(`.sidebar a[data-stage="${nextStage}"]`);
            if (nextLink) {
              const nextProblemId = nextLink.dataset.problemId;
              nextLink.style.opacity = '1';
              nextLink.parentElement.classList.remove('locked');

              const newLink = nextLink.cloneNode(true);
              nextLink.parentNode.replaceChild(newLink, nextLink);
              newLink.addEventListener('click', e => {
                e.preventDefault();
                window.location.href = `/problem/${nextProblemId}`;
              });
            }

            resultMessage.textContent = "✅ 정답입니다!";
            resultMessage.style.color = "green";
          } else {
            alert("서버 오류로 정답 처리 실패");
            console.error("서버 응답:", data);
          }
        })
        .catch(err => {
          alert("⚠️ 서버 통신 중 오류 발생");
          console.error("Fetch error:", err);
        });
      } else {
        resultMessage.textContent = "❌ 오답입니다.";
        resultMessage.style.color = "red";
      }
    });
  }

  // ✅ 풀이 방법 토글 버튼 처리
  const solutionButton = document.getElementById('solution-button');
  const solutionBox = document.getElementById('solution-box');
  if (solutionButton && solutionBox) {
    solutionButton.addEventListener('click', () => {
      solutionBox.classList.toggle('hidden');
    });
  }
});
