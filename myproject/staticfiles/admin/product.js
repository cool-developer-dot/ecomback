// Drag-and-drop multi image upload with preview for ProductImage inlines
(function(){
  document.addEventListener('DOMContentLoaded', function(){
    const inlineGroup = document.querySelectorAll('.inline-group');
    inlineGroup.forEach(group => {
      // Add drop zone above inlines
      const drop = document.createElement('div');
      drop.className = 'upload-dropzone';
      drop.innerHTML = '<strong>Drag & drop images here</strong> or click to select';
      group.parentNode.insertBefore(drop, group);

      const fileInputSelector = 'input[type=file][id$="-image"]';

      function handleFiles(files){
        const inputs = group.querySelectorAll(fileInputSelector);
        let i = 0;
        for (const file of files){
          // Find an empty file input, or add another inline row by clicking Add another
          let target = Array.from(inputs).find(inp => !inp.value);
          if (!target){
            const addBtn = group.querySelector('.add-row a');
            if (addBtn){ addBtn.click(); }
            target = group.querySelectorAll(fileInputSelector)[group.querySelectorAll(fileInputSelector).length - 1];
          }
          const dt = new DataTransfer();
          dt.items.add(file);
          target.files = dt.files;
          // show local preview if a sibling preview element exists
          const preview = target.closest('tr, .form-row')?.querySelector('img');
          if (preview){
            preview.src = URL.createObjectURL(file);
          }
          i++;
        }
      }

      drop.addEventListener('click', () => {
        const first = group.querySelector(fileInputSelector);
        if (first) first.click();
      });
      drop.addEventListener('dragover', (e)=>{ e.preventDefault(); drop.classList.add('dragover'); });
      drop.addEventListener('dragleave', ()=> drop.classList.remove('dragover'));
      drop.addEventListener('drop', (e)=>{
        e.preventDefault(); drop.classList.remove('dragover');
        if (e.dataTransfer?.files?.length){ handleFiles(e.dataTransfer.files); }
      });
    });
  });
})();

