// ===== 댓글 입력 및 등록 =====
document.querySelectorAll('.post-comments').forEach(box => {
  const wrapper = box.querySelector('.comments-wrapper');
  const input = box.querySelector('.comment-input');
  const addBtn = box.querySelector('.add-comment-btn');
  const moreBtn = box.querySelector('.show-more-btn');
  const countSpan = box.closest('.post').querySelector('.comment-count');
  const username = input.dataset.username;

  addBtn.addEventListener('click', addComment);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      addComment();
    }
  });

  function addComment() {
    const text = input.value.trim();
    if (!text || !username) return;

    const postId = input.dataset.postId;

    fetch(`/api/posts/${postId}/comments`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        content: text,
        username: username
      })
    })
    .then(res => res.json())
    .then(data => {
      const commentDiv = document.createElement('div');
      commentDiv.className = 'comment';

      const link = document.createElement('a');
      link.href = `/user/${data.username}`;
      link.textContent = `@${data.username}`;
      link.style.marginRight = '6px';
      link.style.textDecoration = 'none';
      link.style.color = '#0077cc';

      const textNode = document.createTextNode(data.content);

      commentDiv.appendChild(link);
      commentDiv.appendChild(textNode);
      wrapper.appendChild(commentDiv);

      input.value = '';
      const allComments = wrapper.querySelectorAll('.comment');
      if (countSpan) countSpan.textContent = `💬 ${allComments.length}`;

      if (wrapper.style.maxHeight && wrapper.style.maxHeight !== '60px') {
        wrapper.style.maxHeight = wrapper.scrollHeight + 'px';
      } else {
        if (allComments.length > 2) {
          const visible = Array.from(allComments).slice(0, 2);
          const height = visible.reduce((sum, el) => sum + el.offsetHeight + 6, 0);
          wrapper.style.maxHeight = height + 'px';
          moreBtn.style.display = 'inline-block';
        }
      }

      // ✅ 클라이언트에서 플래그 조건 감지
      if (data.username === 'sns_admin' && data.content.includes('6단계 풀이 완료')) {
        if (!localStorage.getItem('flag6_shown')) {
          alert('🎉 FLAG{fake_admin_comment_success_XD}');
          localStorage.setItem('flag6_shown', 'true');
        }
      }
    })
    .catch(err => alert('댓글 등록에 실패했습니다.'));
  }
});

// ===== 댓글 더보기/접기 기능 =====
document.querySelectorAll('.post-comments').forEach(box => {
  const wrapper = box.querySelector('.comments-wrapper');
  const comments = wrapper.querySelectorAll('.comment');
  const button = box.querySelector('.show-more-btn');

  if (comments.length <= 2) {
    button?.remove();
    return;
  }

  const visibleHeight = Array.from(comments).slice(0, 2)
    .reduce((sum, el) => sum + el.offsetHeight + 6, 0);

  wrapper.style.maxHeight = visibleHeight + 'px';
  let expanded = false;

  button.addEventListener('click', () => {
    expanded = !expanded;

    if (expanded) {
      wrapper.style.maxHeight = wrapper.scrollHeight + 'px';
      button.textContent = '접기';
    } else {
      wrapper.style.maxHeight = visibleHeight + 'px';
      button.textContent = '더보기';
    }
  });
});

// ===== 좋아요 토글 기능 =====
document.querySelectorAll('.like-btn').forEach(button => {
  button.addEventListener('click', () => {
    const postId = button.dataset.postId;
    const liked = button.classList.contains('liked');

    fetch(`/api/posts/${postId}/like`, {
      method: liked ? 'DELETE' : 'POST'
    })
    .then(res => res.json())
    .then(data => {
      button.classList.toggle('liked', data.liked);
      button.setAttribute('data-count', data.like_count);
      button.textContent = `${data.liked ? '❤️' : '🤍'} ${data.like_count}`;
    })
    .catch(err => alert('좋아요 처리에 실패했습니다.'));
  });
});

// ===== 햄버거 메뉴 토글 =====
document.querySelector('.menu-icon')?.addEventListener('click', () => {
  document.querySelector('.mobile-menu')?.classList.toggle('active');
});

// ===== 이미지 클릭 시 모달 확대 =====
const modal = document.getElementById('image-modal');
const modalImg = document.getElementById('modal-img');
const closeBtn = modal.querySelector('.close');
const overlay = modal.querySelector('.modal-overlay');
let zoomLevel = 1;

document.querySelectorAll('.post-image img').forEach(img => {
  img.style.cursor = 'pointer';
  img.addEventListener('click', () => {
    modal.style.display = 'block';
    modalImg.src = img.src;
    zoomLevel = 1;
    modalImg.style.transform = 'translate(-50%, -50%) scale(1)';
    modalImg.style.cursor = 'zoom-in';
  });
});

closeBtn.onclick = () => modal.style.display = 'none';
overlay.onclick = () => modal.style.display = 'none';
window.onkeydown = e => {
  if (e.key === 'Escape') modal.style.display = 'none';
};

modalImg.addEventListener('wheel', (e) => {
  e.preventDefault();
  const delta = e.deltaY > 0 ? -0.1 : 0.1;
  zoomLevel = Math.min(Math.max(zoomLevel + delta, 1), 3);
  modalImg.style.transform = `translate(-50%, -50%) scale(${zoomLevel})`;
  modalImg.style.cursor = zoomLevel > 1 ? 'zoom-out' : 'zoom-in';
});

// ===== 업로드 버튼 토글 =====
const toggle = document.getElementById('uploadToggle');
const menu = document.getElementById('uploadMenu');
const icon = document.getElementById('uploadIcon');

toggle.addEventListener('click', () => {
  toggle.classList.toggle('active');
  menu.classList.toggle('active');
});
