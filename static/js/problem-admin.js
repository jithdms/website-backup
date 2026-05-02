document.addEventListener('DOMContentLoaded', () => {
  // Smooth scroll for sidebar
  document.querySelectorAll('.menu-button').forEach(button => {
    button.addEventListener('click', e => {
      e.preventDefault();
      const targetId = button.getAttribute('href').slice(1);
      const target = document.getElementById(targetId);
      if (target) target.scrollIntoView({ behavior: 'smooth' });
    });
  });

  // 추가: 수정 모달 생성
  const modal = document.createElement('div');
  modal.id = 'editModal';
  modal.style.position = 'fixed';
  modal.style.top = '0';
  modal.style.left = '0';
  modal.style.width = '100vw';
  modal.style.height = '100vh';
  modal.style.background = 'rgba(0,0,0,0.5)';
  modal.style.display = 'none';
  modal.style.justifyContent = 'center';
  modal.style.alignItems = 'center';
  modal.innerHTML = `
    <div style="background:white;padding:20px;border-radius:8px;max-width:400px;width:90%;">
      <h3>수정할 항목을 선택하세요</h3>
      <form id="editForm">
        <label><input type="checkbox" name="field" value="0"> 단계</label><br>
        <label><input type="checkbox" name="field" value="1"> 이미지 URL</label><br>
        <label><input type="checkbox" name="field" value="2"> 제목</label><br>
        <label><input type="checkbox" name="field" value="3"> 목표</label><br>
        <label><input type="checkbox" name="field" value="4"> 설명</label><br><br>
        <button type="submit">수정하기</button>
        <button type="button" id="cancelEdit">취소</button>
      </form>
    </div>
  `;
  document.body.appendChild(modal);

  let currentEditRow = null;

  document.querySelectorAll('button').forEach(button => {
    const text = button.textContent.trim();

    if (text === '수정' && !button.classList.contains('edit-memo')) {
      button.addEventListener('click', () => {
        currentEditRow = button.closest('tr');
        modal.style.display = 'flex';
      });
    }

    if (text === '삭제' && !button.classList.contains('delete-memo')) {
      button.addEventListener('click', () => {
        const confirmText = prompt('삭제하시겠습니까? "삭제합니다"를 정확히 입력해주세요.');
        if (confirmText === '삭제합니다') {
          const row = button.closest('tr');
          if (row) row.remove();
          alert('삭제되었습니다.');
        } else {
          alert('삭제가 취소되었습니다.');
        }
      });
    }

    if (text === '차단') {
      button.addEventListener('click', () => {
        const reason = prompt('차단 하시겠습니까? 차단 사유를 입력해주세요.');
        if (!reason || reason.trim() === '') {
          alert('차단이 취소되었습니다.');
        } else {
          alert('차단되었습니다. 사유: ' + reason);
        }
      });
    }

    if (text === '확인') {
      button.addEventListener('click', () => {
        alert('신고 상세 정보를 표시합니다. (추후 구현)');
      });
    }

    if (text === '답변') {
      button.addEventListener('click', () => {
        const reply = prompt('사용자에게 보낼 답변을 입력하세요:');
        if (reply && reply.trim()) {
          alert('답변이 전송되었습니다: ' + reply);
        } else {
          alert('답변이 취소되었습니다.');
        }
      });
    }
  });

  document.getElementById('editForm').addEventListener('submit', async e => {
    e.preventDefault();
    const fields = ['단계', '이미지 URL', '제목', '목표', '설명'];
    const dbFields = ['stage', 'image_path', 'title', 'objective', 'description'];
    const selected = Array.from(document.querySelectorAll('#editForm input[name=field]:checked'));
    if (!selected.length || !currentEditRow) return;

    const stage = currentEditRow.cells[0].textContent.trim();
    const updateData = { stage };

    selected.forEach(input => {
      const index = parseInt(input.value);
      const fieldName = dbFields[index];
      const cell = currentEditRow.cells[index];
      const oldValue = index === 1
        ? cell.querySelector('img')?.src || ''
        : cell.textContent.trim();

      const newValue = prompt(`새로운 ${fields[index]} 값을 입력하세요:`, oldValue);
      if (newValue !== null && newValue !== oldValue) {
        updateData[fieldName] = newValue;
      }
    });

    const res = await fetch('/admin/edit-problem', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams(updateData)
    });

    if (res.ok) {
      alert('수정 완료');
      location.reload();
    } else {
      alert('수정 실패');
    }

    modal.style.display = 'none';
  });

  document.getElementById('cancelEdit').addEventListener('click', () => {
    modal.style.display = 'none';
  });

  // 메모 저장
  const notesCard = document.getElementById('notes');
  const saveButton = notesCard.querySelector('button');
  const textarea = notesCard.querySelector('textarea');

  saveButton.addEventListener('click', async (e) => {
    e.preventDefault();
    const text = textarea.value.trim();
    if (!text) return;

    const res = await fetch('/admin/save-note', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ note: text })
    });

    if (res.ok) {
      alert('메모가 저장되었습니다.');
      location.reload();
    } else {
      alert('저장 실패');
    }
  });

  // 메모 수정 및 삭제
  const memoContainer = document.querySelector('.memo-container');
  if (memoContainer) {
    memoContainer.querySelectorAll('.memo-box').forEach(box => {
      const noteId = box.dataset.noteId;

      box.querySelector('.edit-memo').addEventListener('click', async () => {
        const p = box.querySelector('p');
        const newText = prompt('메모를 수정하세요:', p.textContent);
        if (!newText) return;

        const res = await fetch('/admin/edit-note', {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: new URLSearchParams({ id: noteId, note: newText })
        });

        if (res.ok) {
          p.textContent = newText;
          alert('수정되었습니다.');
        } else {
          alert('수정 실패');
        }
      });

      box.querySelector('.delete-memo').addEventListener('click', async () => {
        if (!confirm('정말 삭제하시겠습니까?')) return;

        const res = await fetch('/admin/delete-note', {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: new URLSearchParams({ id: noteId })
        });

        if (res.ok) {
          box.remove();
          alert('삭제되었습니다.');
        } else {
          alert('삭제 실패');
        }
      });
    });
  }

  // 자동 더보기 버튼
  document.querySelectorAll('.card').forEach(card => {
    const table = card.querySelector('table');
    if (!table) return;

    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody?.rows || []);
    if (rows.length <= 2) return;

    rows.slice(2).forEach(row => row.classList.add('hidden-row'));

    const button = document.createElement('button');
    button.textContent = '더보기';
    button.className = 'show-more-btn';
    card.appendChild(button);

    button.addEventListener('click', () => {
      const isExpanded = button.dataset.expanded === 'true';
      rows.slice(2).forEach(row => {
        row.style.display = isExpanded ? 'none' : 'table-row';
      });
      button.textContent = isExpanded ? '더보기' : '접기';
      button.dataset.expanded = !isExpanded;
    });
  });

  // 유저 삭제
  document.querySelectorAll('.delete-user').forEach(button => {
    button.addEventListener('click', async () => {
      const userId = button.dataset.id;
      if (!confirm('정말 이 사용자를 삭제하시겠습니까?')) return;

      const res = await fetch('/admin/delete-user', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ id: userId })
      });

      if (res.ok) {
        button.closest('tr').remove();
        alert('삭제 완료');
      } else {
        alert('삭제 실패');
      }
    });
  });
});

document.querySelectorAll('#posts .btn-group button:nth-child(2)').forEach(button => {
  button.addEventListener('click', async () => {
    const row = button.closest('tr');
    const stage = row.cells[0].textContent.trim();
    if (!confirm(`${stage}단계 문제를 삭제하시겠습니까?`)) return;

    const res = await fetch('/admin/delete-problem', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ stage })
    });

    if (res.ok) {
      row.remove();
      alert('삭제 완료');
    } else {
      alert('삭제 실패');
    }
  });
});
