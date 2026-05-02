document.addEventListener('DOMContentLoaded', () => {
  const editButtons = document.querySelectorAll('.edit-button');
  const modal = document.getElementById('editModal');
  const editForm = document.getElementById('editForm');
  const postIdInput = document.getElementById('edit-post-id');
  const contentInput = document.getElementById('edit-content');
  const imagePreview = document.getElementById('current-image-preview');
  const deleteCheckbox = document.getElementById('delete-image');

  editButtons.forEach(button => {
    button.addEventListener('click', () => {
      const postId = button.dataset.id;
      const content = button.dataset.content;
      const imagePath = button.dataset.image;

      postIdInput.value = postId;
      contentInput.value = content;
      editForm.action = `/sns-admin/posts/${postId}/edit`;

      // 이미지 미리보기
      if (imagePath && imagePath !== 'None') {
        imagePreview.src = imagePath;
        imagePreview.style.display = 'block';
        deleteCheckbox.checked = false;
        deleteCheckbox.disabled = false;
      } else {
        imagePreview.style.display = 'none';
        deleteCheckbox.checked = false;
        deleteCheckbox.disabled = true;
      }

      modal.style.display = 'flex';
    });
  });

  // 폼 전송 시 기본 제출 (fetch 사용 시 이미지 못 보냄)
  editForm.addEventListener('submit', (e) => {
    // 만약 AJAX로 처리할 필요 없으면 이 부분 제거하거나 그대로 유지
    // e.preventDefault(); // ← fetch로 전송하려면 사용
  });

  // 모달 닫기
  window.closeModal = function () {
    modal.style.display = 'none';
  };
});
