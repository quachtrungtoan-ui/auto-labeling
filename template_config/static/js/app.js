(function () {
    const fieldCanvas = new FieldCanvas('canvas');

    // State
    let currentImage = null;
    let currentImageUrl = null;
    let originalWidth = 0;
    let originalHeight = 0;
    let currentTemplateName = '';
    let currentFilename = '';

    // DOM refs
    const $ = id => document.getElementById(id);
    const statusEl = $('status');
    const noSelection = $('noSelection');
    const fieldProps = $('fieldProps');
    const propName = $('propName');
    const propType = $('propType');
    const propX = $('propX');
    const propY = $('propY');
    const propW = $('propW');
    const propH = $('propH');
    const propWidthSlider = $('propWidthSlider');
    const propHeightSlider = $('propHeightSlider');

    function setStatus(msg, type) {
        statusEl.textContent = msg;
        statusEl.style.background = type === 'error' ? 'rgba(220,53,69,0.3)' :
                                    type === 'ok' ? 'rgba(40,167,69,0.3)' :
                                    'rgba(255,255,255,0.1)';
    }

    // --- File Upload ---
    $('btnUpload').addEventListener('click', () => $('fileInput').click());
    $('fileInput').addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append('file', file);

        try {
            const res = await fetch('/api/upload', { method: 'POST', body: formData });
            const data = await res.json();
            if (data.error) { setStatus(data.error, 'error'); return; }

            currentImageUrl = data.url;
            originalWidth = data.width;
            originalHeight = data.height;
            currentTemplateName = file.name.replace(/\.[^/.]+$/, '');
            currentFilename = '';

            fieldCanvas.clear();
            fieldCanvas.loadImage(data.url, data.width, data.height);
            setStatus(`Loaded: ${file.name} (${data.width}×${data.height})`, 'ok');
        } catch (err) {
            setStatus('Upload failed: ' + err.message, 'error');
        }
        e.target.value = '';
    });

    // --- Canvas field events ---
    fieldCanvas.onFieldCreated = (fieldId) => {
        setStatus(`Field ${fieldId} created`, 'ok');
    };

    fieldCanvas.onFieldSelect = (field) => {
        noSelection.classList.add('hidden');
        fieldProps.classList.remove('hidden');
        propName.value = field.name;
        propType.value = field.type;
        propX.textContent = field.x;
        propY.textContent = field.y;
        propW.textContent = field.width;
        propH.textContent = field.height;
        propWidthSlider.value = field.width;
        propHeightSlider.value = field.height;
    };

    fieldCanvas.onFieldDeselect = () => {
        noSelection.classList.remove('hidden');
        fieldProps.classList.add('hidden');
    };

    // --- Toolbar buttons ---
    $('btnAddField').addEventListener('click', () => {
        fieldCanvas.setAddingField(true);
        setStatus('Click and drag on canvas to draw a field', '');
    });

    $('btnDeleteField').addEventListener('click', () => {
        fieldCanvas.deleteSelected();
        setStatus('Field deleted', '');
    });

    $('btnApplyProps').addEventListener('click', () => {
        const name = propName.value.trim();
        if (!name) { setStatus('Field name is required', 'error'); return; }

        fieldCanvas.updateSelectedField({
            name: name,
            type: propType.value,
            x: fieldCanvas.selectedField ? Math.round(fieldCanvas.selectedField.left) : 0,
            y: fieldCanvas.selectedField ? Math.round(fieldCanvas.selectedField.top) : 0,
            width: parseInt(propWidthSlider.value),
            height: parseInt(propHeightSlider.value),
        });
        setStatus(`Field "${name}" updated`, 'ok');
    });

    // Sync sliders with text values
    propWidthSlider.addEventListener('input', () => {
        propW.textContent = propWidthSlider.value;
    });
    propHeightSlider.addEventListener('input', () => {
        propH.textContent = propHeightSlider.value;
    });

    // --- Snap toggle ---
    $('chkSnap').addEventListener('change', (e) => {
        fieldCanvas.snap = e.target.checked ? 20 : 0;
    });

    // --- Save dialog ---
    $('btnSave').addEventListener('click', () => {
        if (!currentImageUrl) { setStatus('Please upload a form image first', 'error'); return; }
        const fields = fieldCanvas.getFields();
        if (fields.length === 0) { setStatus('No fields defined', 'error'); return; }

        $('saveTemplateName').value = currentTemplateName;
        $('saveFilename').value = currentTemplateName + '.json';
        $('saveDialog').classList.remove('hidden');
    });

    $('btnSaveCancel').addEventListener('click', () => {
        $('saveDialog').classList.add('hidden');
    });

    $('btnSaveConfirm').addEventListener('click', async () => {
        const templateName = $('saveTemplateName').value.trim() || 'untitled';
        const filename = $('saveFilename').value.trim() || (templateName + '.json');

        const fields = fieldCanvas.getFields();
        const imageName = currentImageUrl.split('/').pop();

        const payload = {
            template_name: templateName,
            template_image: imageName,
            original_image_width: originalWidth,
            original_image_height: originalHeight,
            filename: filename,
            fields: fields,
        };

        try {
            const res = await fetch('/api/templates', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            const data = await res.json();
            if (data.error) { setStatus(data.error, 'error'); return; }
            currentFilename = data.filename;
            currentTemplateName = templateName;
            setStatus(`Saved: ${data.filename}`, 'ok');
            $('saveDialog').classList.add('hidden');
        } catch (err) {
            setStatus('Save failed: ' + err.message, 'error');
        }
    });

    // --- Load dialog ---
    $('btnLoad').addEventListener('click', async () => {
        try {
            const res = await fetch('/api/templates');
            const templates = await res.json();
            const select = $('templateSelect');
            select.innerHTML = '';
            if (templates.length === 0) {
                select.innerHTML = '<option disabled>No templates found</option>';
            } else {
                templates.forEach(t => {
                    const opt = document.createElement('option');
                    opt.value = t.filename;
                    opt.textContent = `${t.name} (${t.fields_count} fields)`;
                    select.appendChild(opt);
                });
            }
            $('loadDialog').classList.remove('hidden');
        } catch (err) {
            setStatus('Failed to load template list: ' + err.message, 'error');
        }
    });

    $('btnLoadCancel').addEventListener('click', () => {
        $('loadDialog').classList.add('hidden');
    });

    $('btnLoadConfirm').addEventListener('click', async () => {
        const select = $('templateSelect');
        const filename = select.value;
        if (!filename) { setStatus('Please select a template', 'error'); return; }

        try {
            const res = await fetch(`/api/templates/${filename}`);
            const data = await res.json();
            if (data.error) { setStatus(data.error, 'error'); return; }

            fieldCanvas.clear();
            currentTemplateName = data.template_name;
            currentFilename = filename;

            // Load image
            const imgUrl = `/api/uploads/${data.template_image}`;
            currentImageUrl = imgUrl;
            originalWidth = data.original_image_width || 800;
            originalHeight = data.original_image_height || 600;

            fieldCanvas.loadImage(imgUrl, originalWidth, originalHeight);

            // Add fields
            data.fields.forEach(f => {
                fieldCanvas.addField({
                    id: f.id,
                    name: f.name,
                    type: f.type,
                    x: f.bbox.x,
                    y: f.bbox.y,
                    width: f.bbox.width,
                    height: f.bbox.height,
                });
            });

            fieldCanvas._updateFieldLabels();
            setStatus(`Loaded: ${data.template_name} (${data.fields.length} fields)`, 'ok');
            $('loadDialog').classList.add('hidden');
        } catch (err) {
            setStatus('Load failed: ' + err.message, 'error');
        }
    });

    $('btnLoadDelete').addEventListener('click', async () => {
        const select = $('templateSelect');
        const filename = select.value;
        if (!filename) return;
        if (!confirm(`Delete "${filename}"?`)) return;

        try {
            await fetch(`/api/templates/${filename}`, { method: 'DELETE' });
            select.querySelector(`option[value="${filename}"]`)?.remove();
            setStatus(`Deleted: ${filename}`, 'ok');
        } catch (err) {
            setStatus('Delete failed: ' + err.message, 'error');
        }
    });

    // --- Export JSON ---
    $('btnExport').addEventListener('click', () => {
        const fields = fieldCanvas.getFields();
        if (fields.length === 0) { setStatus('No fields to export', 'error'); return; }

        const payload = {
            template_name: currentTemplateName || 'untitled',
            template_image: currentImageUrl ? currentImageUrl.split('/').pop() : '',
            original_image_width: originalWidth,
            original_image_height: originalHeight,
            fields: fields,
        };

        const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = (currentTemplateName || 'template') + '.json';
        a.click();
        URL.revokeObjectURL(url);
        setStatus('Exported JSON', 'ok');
    });

    // --- Crop Preview ---
    $('btnPreview').addEventListener('click', async () => {
        const fields = fieldCanvas.getFields();
        if (fields.length === 0 || !currentImageUrl) {
            setStatus('No fields or image to preview', 'error');
            return;
        }

        const container = $('cropPreviewContainer');
        container.innerHTML = '';

        const img = new Image();
        img.crossOrigin = 'anonymous';
        img.src = currentImageUrl;

        await new Promise((resolve, reject) => {
            img.onload = resolve;
            img.onerror = reject;
        });

        const scale = fieldCanvas.getImageScale();

        fields.forEach(f => {
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            const bx = Math.round(f.bbox.x * scale);
            const by = Math.round(f.bbox.y * scale);
            const bw = Math.round(f.bbox.width * scale);
            const bh = Math.round(f.bbox.height * scale);

            canvas.width = bw;
            canvas.height = bh;

            ctx.drawImage(img, bx, by, bw, bh, 0, 0, bw, bh);

            const div = document.createElement('div');
            div.className = 'crop-item';
            div.innerHTML = `
                <img src="${canvas.toDataURL()}" alt="${f.name}">
                <div class="crop-label">${f.name} (${f.bbox.width}×${f.bbox.height})</div>
            `;
            container.appendChild(div);
        });

        $('cropPreviewDialog').classList.remove('hidden');
    });

    $('btnCropClose').addEventListener('click', () => {
        $('cropPreviewDialog').classList.add('hidden');
    });

    // --- Keyboard shortcuts ---
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Delete' || e.key === 'Backspace') {
            if (document.activeElement?.tagName === 'INPUT' || document.activeElement?.tagName === 'SELECT') return;
            fieldCanvas.deleteSelected();
        }
        if (e.key === 'Escape') {
            fieldCanvas.setAddingField(false);
            document.querySelectorAll('.dialog-overlay:not(.hidden)').forEach(el => {
                el.classList.add('hidden');
            });
        }
        if (e.key === 'n' || e.key === 'N') {
            if (!e.ctrlKey && !e.metaKey) {
                fieldCanvas.setAddingField(true);
                setStatus('Click and drag to draw a field', '');
            }
        }
    });

    setStatus('Ready. Upload a form image to start.', '');
})();
