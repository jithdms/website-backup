document.addEventListener('DOMContentLoaded', () => {
  // 이미지 모달 열기
  document.querySelectorAll('.post-img').forEach(img => {
    img.addEventListener('click', () => {
      const modal = document.getElementById('imageModal');
      const modalImage = document.getElementById('modalImage');
      modalImage.src = img.dataset.src;
      modal.classList.remove('hidden');
    });
  });

  // 모달 닫기
  document.querySelectorAll('.close').forEach(btn => {
    btn.addEventListener('click', () => {
      btn.closest('.modal').classList.add('hidden');
    });
  });

  document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', e => {
      if (e.target === modal) {
        modal.classList.add('hidden');
      }
    });
  });

  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      document.querySelectorAll('.modal').forEach(modal => {
        modal.classList.add('hidden');
      });
    }
  });

  // 팔로워/팔로잉 모달
  document.getElementById('followerBtn')?.addEventListener('click', () => {
    document.getElementById('modalTitle').textContent = '팔로워';
    document.getElementById('modal').classList.remove('hidden');
  });
  document.getElementById('followingBtn')?.addEventListener('click', () => {
    document.getElementById('modalTitle').textContent = '팔로잉';
    document.getElementById('modal').classList.remove('hidden');
  });

  const currentUser = document.querySelector('.mypage')?.dataset.currentUser;
  const followBtn = document.getElementById('followBtn');
  const username = document.querySelector('.follow-action')?.dataset.username;

  if (followBtn && username) {
    followBtn.addEventListener('click', () => {
      const isFollowing = followBtn.textContent === '팔로잉';
      const method = isFollowing ? 'DELETE' : 'POST';

      fetch(`/api/follow/${username}`, { method })
        .then(res => res.json())
        .then(data => {
          if (data.status === 'ok') {
            followBtn.textContent = isFollowing ? '팔로우' : '팔로잉';

            // ✅ 항상 갱신
            document.getElementById('followerCount').textContent = data.follower_count;
            document.getElementById('followingCount').textContent = data.following_count;
          } else {
            alert(data.message || '팔로우 처리 오류');
          }
        })
        .catch(err => {
          console.error("팔로우 오류:", err);
          alert("팔로우 처리 중 오류가 발생했습니다.");
        });
    });
  }

  // 즐겨찾기
  const favoriteBtn = document.getElementById('favoriteBtn');
  if (favoriteBtn && username) {
    favoriteBtn.addEventListener('click', () => {
      fetch(`/api/favorite/${username}`, { method: 'POST' })
        .then(res => res.json())
        .then(data => {
          alert(data.message || '즐겨찾기 처리 완료');
        })
        .catch(err => {
          console.error("즐겨찾기 오류:", err);
          alert("즐겨찾기 처리 중 오류가 발생했습니다.");
        });
    });
  }

  // 설정 모달 열기
  const settingsBtn = document.getElementById('settingsBtn');
  const settingsModal = document.getElementById('settingsModal');
  if (settingsBtn && settingsModal) {
    settingsBtn.addEventListener('click', () => {
      settingsModal.classList.remove('hidden');
    });
  }

  // 설정 폼 제출
  const settingsForm = document.getElementById('settingsForm');
  if (settingsForm) {
    settingsForm.addEventListener('submit', e => {
      e.preventDefault();

      const formData = new FormData(settingsForm);
      const new_username = formData.get('new_username').trim();
      const new_password = formData.get('new_password').trim();

      fetch('/api/sns/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ new_username, new_password })
      })
        .then(res => res.json())
        .then(data => {
          if (data.status === 'ok') {
            alert("✅ 정보가 변경되었습니다!");
            if (new_username) {
              history.replaceState(null, '', `/user/${new_username}`);
            }
            window.location.reload();
          } else {
            alert(data.message || "변경 실패");
          }
        });
    });
  }
});

function tryCloseWindow() {
  window.close();
  setTimeout(() => {
    window.location.href = '/problem-list';
  }, 300); // 닫히지 않으면 리스트로 이동
}