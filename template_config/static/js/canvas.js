class FieldCanvas {
    constructor(canvasId) {
        this.canvas = new fabric.Canvas(canvasId, {
            preserveObjectStacking: true,
            selection: true,
            backgroundColor: '#ffffff',
        });

        this.fields = [];
        this.selectedField = null;
        this.isAddingField = false;
        this.startX = 0;
        this.startY = 0;
        this.tempRect = null;
        this.snap = 20;

        this._bindEvents();
    }

    _bindEvents() {
        this.canvas.on('mouse:down', (opt) => this._onMouseDown(opt));
        this.canvas.on('mouse:move', (opt) => this._onMouseMove(opt));
        this.canvas.on('mouse:up', (opt) => this._onMouseUp(opt));
        this.canvas.on('selection:created', (opt) => this._onSelect(opt));
        this.canvas.on('selection:updated', (opt) => this._onSelect(opt));
        this.canvas.on('selection:cleared', () => this._onDeselect());
        this.canvas.on('object:modified', (opt) => this._onModified(opt));
    }

    _snap(val) {
        if (!this.snap) return val;
        return Math.round(val / this.snap) * this.snap;
    }

    _onMouseDown(opt) {
        if (!this.isAddingField) return;

        const ptr = this.canvas.getPointer(opt.e);
        this.startX = this._snap(ptr.x);
        this.startY = this._snap(ptr.y);

        this.tempRect = new fabric.Rect({
            left: this.startX,
            top: this.startY,
            width: 0,
            height: 0,
            fill: 'rgba(67, 97, 238, 0.15)',
            stroke: '#4361ee',
            strokeWidth: 2,
            strokeDashArray: [4, 4],
            selectable: false,
            evented: false,
        });
        this.canvas.add(this.tempRect);
    }

    _onMouseMove(opt) {
        if (!this.isAddingField || !this.tempRect) return;

        const ptr = this.canvas.getPointer(opt.e);
        const x = this._snap(ptr.x);
        const y = this._snap(ptr.y);

        this.tempRect.set({
            width: Math.abs(x - this.startX),
            height: Math.abs(y - this.startY),
        });

        if (x < this.startX) this.tempRect.set({ left: x });
        if (y < this.startY) this.tempRect.set({ top: y });

        this.canvas.renderAll();
    }

    _onMouseUp(opt) {
        if (!this.isAddingField || !this.tempRect) return;

        const w = this.tempRect.width;
        const h = this.tempRect.height;

        if (w > 10 && h > 10) {
            const rect = new fabric.Rect({
                left: this.tempRect.left,
                top: this.tempRect.top,
                width: w,
                height: h,
                fill: 'rgba(67, 97, 238, 0.08)',
                stroke: '#4361ee',
                strokeWidth: 2,
                cornerColor: '#4361ee',
                cornerSize: 8,
                cornerStyle: 'circle',
                transparentCorners: false,
                borderColor: '#4361ee',
                padding: 2,
            });

            this.canvas.remove(this.tempRect);
            this.tempRect = null;

            const fieldId = 'field_' + Math.random().toString(16).slice(2, 10);
            rect._fieldId = fieldId;
            rect._fieldName = '';
            rect._fieldType = 'text';

            this.canvas.add(rect);
            this.canvas.setActiveObject(rect);
            this.canvas.renderAll();

            if (this.onFieldCreated) {
                this.onFieldCreated(fieldId);
            }
        } else {
            this.canvas.remove(this.tempRect);
            this.tempRect = null;
        }

        this.isAddingField = false;
    }

    _onSelect(opt) {
        const obj = opt.selected?.[0];
        if (!obj || obj.type !== 'rect') {
            this._onDeselect();
            return;
        }

        this.selectedField = obj;
        if (this.onFieldSelect) {
            this.onFieldSelect({
                id: obj._fieldId,
                name: obj._fieldName || '',
                type: obj._fieldType || 'text',
                x: Math.round(obj.left),
                y: Math.round(obj.top),
                width: Math.round(obj.width * obj.scaleX),
                height: Math.round(obj.height * obj.scaleY),
            });
        }
    }

    _onDeselect() {
        this.selectedField = null;
        if (this.onFieldDeselect) {
            this.onFieldDeselect();
        }
    }

    _onModified(opt) {
        const obj = opt.target;
        if (!obj || obj.type !== 'rect') return;

        if (this.snap) {
            obj.set({
                left: this._snap(obj.left),
                top: this._snap(obj.top),
            });
            this.canvas.renderAll();
        }

        if (this.selectedField === obj && this.onFieldSelect) {
            this.onFieldSelect({
                id: obj._fieldId,
                name: obj._fieldName || '',
                type: obj._fieldType || 'text',
                x: Math.round(obj.left),
                y: Math.round(obj.top),
                width: Math.round(obj.width * obj.scaleX),
                height: Math.round(obj.height * obj.scaleY),
            });
        }
    }

    addField(data) {
        const rect = new fabric.Rect({
            left: data.x || 0,
            top: data.y || 0,
            width: data.width || 100,
            height: data.height || 40,
            fill: 'rgba(67, 97, 238, 0.08)',
            stroke: '#4361ee',
            strokeWidth: 2,
            cornerColor: '#4361ee',
            cornerSize: 8,
            cornerStyle: 'circle',
            transparentCorners: false,
            borderColor: '#4361ee',
            padding: 2,
        });

        rect._fieldId = data.id || ('field_' + Math.random().toString(16).slice(2, 10));
        rect._fieldName = data.name || '';
        rect._fieldType = data.type || 'text';

        this.canvas.add(rect);
        this.canvas.renderAll();
        return rect;
    }

    setAddingField(val) {
        this.isAddingField = val;
        if (val) {
            this.canvas.selection = false;
            this.canvas.defaultCursor = 'crosshair';
            this.canvas.renderAll();
        } else {
            this.canvas.selection = true;
            this.canvas.defaultCursor = 'default';
            this.canvas.renderAll();
        }
    }

    deleteSelected() {
        const active = this.canvas.getActiveObject();
        if (active && active.type === 'rect') {
            this.canvas.remove(active);
            this.canvas.discardActiveObject();
            this.canvas.renderAll();
            this._onDeselect();
        }
    }

    updateSelectedField(props) {
        if (!this.selectedField) return;
        const obj = this.selectedField;
        obj._fieldName = props.name || '';
        obj._fieldType = props.type || 'text';
        obj.set({
            left: props.x,
            top: props.y,
        });
        obj.set({
            width: props.width / (obj.scaleX || 1),
            height: props.height / (obj.scaleY || 1),
        });
        this.canvas.renderAll();

        // Add label on canvas
        this._updateFieldLabels();

        if (this.onFieldSelect) {
            this.onFieldSelect({
                id: obj._fieldId,
                name: obj._fieldName,
                type: obj._fieldType,
                x: Math.round(obj.left),
                y: Math.round(obj.top),
                width: Math.round(obj.width * obj.scaleX),
                height: Math.round(obj.height * obj.scaleY),
            });
        }
    }

    _updateFieldLabels() {
        // Remove old text labels
        const toRemove = [];
        this.canvas.getObjects().forEach(obj => {
            if (obj.type === 'textbox' && obj._isFieldLabel) {
                toRemove.push(obj);
            }
        });
        toRemove.forEach(obj => this.canvas.remove(obj));

        // Add labels for all rects
        this.canvas.getObjects().forEach(obj => {
            if (obj.type === 'rect' && obj._fieldName) {
                const label = new fabric.Textbox(obj._fieldName, {
                    left: obj.left + 4,
                    top: obj.top + 2,
                    fontSize: 11,
                    fill: '#4361ee',
                    fontFamily: 'monospace',
                    fontWeight: 'bold',
                    width: obj.width * obj.scaleX - 8,
                    height: 16,
                    selectable: false,
                    evented: false,
                    _isFieldLabel: true,
                    charSpacing: 50,
                });
                this.canvas.add(label);
            }
        });

        this.canvas.renderAll();
    }

    loadImage(url, width, height) {
        const maxW = 900;
        const maxH = 700;
        let scale = 1;

        if (width > maxW || height > maxH) {
            scale = Math.min(maxW / width, maxH / height, 1);
        }

        fabric.Image.fromURL(url, (img) => {
            img.set({
                scaleX: scale,
                scaleY: scale,
                selectable: false,
                evented: false,
                _isBackground: true,
            });
            this.canvas.setDimensions({
                width: Math.round(width * scale),
                height: Math.round(height * scale),
            });
            this.canvas.setBackgroundImage(img, this.canvas.renderAll.bind(this.canvas));
            this._imageScale = scale;
        }, { crossOrigin: 'anonymous' });
    }

    getFields() {
        const fields = [];
        this.canvas.getObjects().forEach(obj => {
            if (obj.type === 'rect') {
                fields.push({
                    id: obj._fieldId,
                    name: obj._fieldName || '',
                    type: obj._fieldType || 'text',
                    bbox: {
                        x: Math.round(obj.left / (this._imageScale || 1)),
                        y: Math.round(obj.top / (this._imageScale || 1)),
                        width: Math.round((obj.width * obj.scaleX) / (this._imageScale || 1)),
                        height: Math.round((obj.height * obj.scaleY) / (this._imageScale || 1)),
                    },
                });
            }
        });
        return fields;
    }

    clear() {
        this.canvas.clear();
        this.canvas.backgroundColor = '#ffffff';
        this.fields = [];
        this.selectedField = null;
        this._imageScale = 1;
    }

    getImageScale() {
        return this._imageScale || 1;
    }
}
