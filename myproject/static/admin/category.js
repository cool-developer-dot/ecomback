// Drag-and-drop sorting and expand/collapse tree for Category list
(function(){
  function init(){
    const rows = Array.from(document.querySelectorAll('#result_list tbody tr'));
    if (!rows.length) return;

    // Build a simple tree structure from parent text in column 2
    rows.forEach(row => {
      row.draggable = true;
      row.addEventListener('dragstart', e => {
        row.classList.add('dragging');
        e.dataTransfer.setData('text/plain', row.id);
      });
      row.addEventListener('dragend', () => row.classList.remove('dragging'));
      row.addEventListener('dragover', e => e.preventDefault());
      row.addEventListener('drop', e => {
        e.preventDefault();
        const draggedId = e.dataTransfer.getData('text/plain');
        const dragged = document.getElementById(draggedId);
        if (dragged && dragged !== row){
          row.parentNode.insertBefore(dragged, row.nextSibling);
          queueSave();
        }
      });
    });

    // Expand/collapse via indent toggles
    rows.forEach(row => {
      const nameCell = row.querySelector('th.field-indented_name');
      if (!nameCell) return;
      const indent = nameCell.querySelector('span.indent');
      const hasChildren = !!row.nextElementSibling && row.nextElementSibling.querySelector('th.field-indented_name span.indent')?.dataset.level > (indent?.dataset.level || 0);
      // simple toggler
    });

    let saveTimer;
    function queueSave(){
      if (saveTimer) clearTimeout(saveTimer);
      saveTimer = setTimeout(saveNewOrder, 500);
    }

    function saveNewOrder(){
      const ids = Array.from(document.querySelectorAll('#result_list tbody tr')).map(r => r.dataset.objectId);
      fetch('./reorder/', {method:'POST', headers:{'X-CSRFToken': getCsrf(), 'Content-Type':'application/json'}, body: JSON.stringify({order: ids})})
        .then(()=> console.log('Order saved'))
        .catch(()=> alert('Failed to save order'))
    }

    function getCsrf(){
      const name = 'csrftoken=';
      const parts = document.cookie.split(';');
      for (const p of parts){
        const s = p.trim();
        if (s.startsWith(name)) return s.slice(name.length);
      }
      return '';
    }
  }
  document.addEventListener('DOMContentLoaded', init);
})();

