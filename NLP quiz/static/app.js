document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('quiz-form');
    const fileInput = document.getElementById('file-upload');
    const fileArea = document.getElementById('drop-area');
    const fileMsg = fileArea.querySelector('.file-msg');
    const submitBtn = document.getElementById('submit-btn');
    const btnText = submitBtn.querySelector('span');
    const btnSpinner = document.getElementById('btn-spinner');
    const resultsContainer = document.getElementById('results-container');
    const pctError = document.getElementById('pct-error');
    const theoryPct = document.getElementById('theory-pct');
    const codingPct = document.getElementById('coding-pct');
    const mathPct = document.getElementById('math-pct');

    // Maintain an array of accumulated files
    let selectedFiles = [];

    // File Drag & Drop UI Let UX
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        fileArea.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        fileArea.addEventListener(eventName, () => fileArea.classList.add('dragover'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        fileArea.addEventListener(eventName, () => fileArea.classList.remove('dragover'), false);
    });

    fileArea.addEventListener('drop', handleDrop, false);

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length) {
            addFiles(files);
        }
    }

    fileInput.addEventListener('change', function() {
        if (this.files && this.files.length > 0) {
            addFiles(this.files);
        }
        // Reset input so the same files can trigger change again if needed
        this.value = '';
    });

    function addFiles(files) {
        for (let i = 0; i < files.length; i++) {
            // Prevent exact duplicates by name and size
            const isDuplicate = selectedFiles.some(f => f.name === files[i].name && f.size === files[i].size);
            if (!isDuplicate) {
                selectedFiles.push(files[i]);
            }
        }
        updateFileMessage();
    }

    function removeFile(index) {
        selectedFiles.splice(index, 1);
        updateFileMessage();
    }

    // Expose removeFile globally so inline onclick can use it
    window.removeFile = removeFile;

    function updateFileMessage() {
        if (selectedFiles.length === 0) {
            fileMsg.innerHTML = "Choose files or drag them here";
            fileArea.classList.remove('has-files');
            return;
        }

        // Add a class so we can style the drop area when it has files
        fileArea.classList.add('has-files');

        let html = `<div style="text-align: left; width: 100%; max-height: 200px; display: flex; flex-direction: column; overflow: hidden; z-index: 10; padding: 10px; background: rgba(0,0,0,0.2); border-radius: 8px;">
            <div style="color:var(--accent); font-weight:600; margin-bottom: 8px;">Selected Files (${selectedFiles.length}):</div>
            <ul style="list-style-type: none; padding: 0; margin: 0; font-size: 0.9em; display: flex; flex-direction: column; gap: 4px; overflow-y: auto; margin-bottom: 10px;">`;
        
        selectedFiles.forEach((f, idx) => {
            html += `<li style="display: flex; justify-content: space-between; align-items: center; background: rgba(255,255,255,0.05); padding: 6px 10px; border-radius: 4px; pointer-events: auto;">
                <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 85%;">📄 ${f.name}</span>
                <button type="button" onclick="removeFile(${idx}); event.preventDefault(); event.stopPropagation();" style="background: rgba(255,0,0,0.1); border: 1px solid rgba(255,0,0,0.3); border-radius: 4px; color: #ff6b6b; cursor: pointer; font-size: 1.1em; padding: 0 6px; z-index: 20;" title="Remove file">&times;</button>
            </li>`;
        });
        
        html += `</ul>
            <div style="text-align: center; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 8px;">
                <button type="button" onclick="document.getElementById('file-upload').click(); event.preventDefault(); event.stopPropagation();" style="display: inline-block; padding: 6px 12px; font-size: 0.85em; font-weight: 500; color: white; background: rgba(255,255,255,0.1); border: 1px dashed rgba(255,255,255,0.3); border-radius: 6px; cursor: pointer; pointer-events: auto; z-index: 20;">+ Add More Files (Drag or Click)</button>
            </div>
        </div>`;
        
        // We ensure we replace the entire inner HTML so no old text remains
        fileMsg.innerHTML = html;
    }

    // Auto-balance Percentages
    function autoBalance(changedInput) {
        let val = parseInt(changedInput.value);
        if (isNaN(val)) val = 0;
        if (val > 100) val = 100;
        if (val < 0) val = 0;
        changedInput.value = val;

        let remainder = 100 - val;
        let inputs = [theoryPct, codingPct, mathPct];
        let others = inputs.filter(i => i !== changedInput);

        let oldVal1 = parseInt(others[0].value) || 0;
        let oldVal2 = parseInt(others[1].value) || 0;
        let oldSum = oldVal1 + oldVal2;

        let split1, split2;

        if (oldSum === 0) {
            split1 = Math.floor(remainder / 2);
            split2 = remainder - split1;
        } else {
            split1 = Math.round((oldVal1 / oldSum) * remainder);
            split2 = remainder - split1;
        }

        others[0].value = split1;
        others[1].value = split2;
        
        pctError.style.display = 'none';
    }

    [theoryPct, codingPct, mathPct].forEach(input => {
        input.addEventListener('change', () => autoBalance(input));
        input.addEventListener('input', () => {
            autoBalance(input);
        });
    });

    // Form Submission Details
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        if (selectedFiles.length === 0) {
            alert("Please select at least one file.");
            return;
        }

        // Percentage Validation is mostly handled by auto-balance, but keep as fallback
        const tVal = parseInt(theoryPct.value) || 0;
        const cVal = parseInt(codingPct.value) || 0;
        const mVal = parseInt(mathPct.value) || 0;
        
        if (tVal + cVal + mVal !== 100) {
            pctError.style.display = 'block';
            return;
        } else {
            pctError.style.display = 'none';
        }

        const formData = new FormData(form);
        formData.delete('files'); // remove any empty file selections
        selectedFiles.forEach((f) => {
            formData.append('files', f);
        });
        
        // UI Loading State
        submitBtn.disabled = true;
        
        let requestedCount = parseInt(document.getElementById('question-count').value) || 5;
        if (requestedCount > 10) {
            btnText.textContent = `Generating (Batched)... Takes ~${Math.ceil(requestedCount/10) * 15}s`;
        } else {
            btnText.textContent = "Analyzing & Generating...";
        }
        btnSpinner.style.display = "block";
        resultsContainer.style.display = "none";
        resultsContainer.innerHTML = "";

        try {
            const response = await fetch('/api/generate', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || "Error generating quiz");
            }

            const data = await response.json();
            renderQuiz(data.questions);

            // Scroll to results
            resultsContainer.style.display = "block";
            setTimeout(() => {
                resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }, 100);

        } catch (error) {
            console.error(error);
            alert(`Failed: ${error.message}`);
        } finally {
            // Restore UI State
            submitBtn.disabled = false;
            btnText.textContent = "Generate Quiz";
            btnSpinner.style.display = "none";
        }
    });

    function renderQuiz(questions) {
        if (!questions || !questions.length) {
            resultsContainer.innerHTML = '<div class="glass-panel"><p>No questions generated. Please try a different text.</p></div>';
            return;
        }

        questions.forEach((q, index) => {
            const card = document.createElement('div');
            card.className = 'glass-panel quiz-card';
            card.style.animationDelay = `${index * 0.15}s`;

            // parse simple markdown formatting from LLM
            const parseSimpleMarkdown = (text) => {
                if (!text) return "";
                let html = String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
                html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
                html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
                html = html.replace(/`([^`]+)`/g, '<code style="background: rgba(255,255,255,0.1); padding: 2px 4px; border-radius: 3px;">$1</code>');
                html = html.replace(/\n/g, '<br>');
                return html;
            };

            // Prepare options HTML safely
            const optionsArray = Array.isArray(q.options) ? q.options : [];
            const optionsHtml = optionsArray.map((opt, i) => {
                const char = String.fromCharCode(65 + i);
                const isCorrect = String(opt).trim() === String(q.answer).trim();
                return `
                    <li class="option-item" data-correct="${isCorrect}">
                        <span class="option-letter">${char}.</span>
                        <span class="option-content">${parseSimpleMarkdown(opt)}</span>
                    </li>
                `;
            }).join('');

            card.innerHTML = `
                <div class="question-header">
                    <span class="q-number">Question ${index + 1}</span>
                </div>
                <div class="question-text">${parseSimpleMarkdown(q.question)}</div>
                ${q.code_snippet ? `<pre style="background: #1e1e1e; color: #d4d4d4; padding: 10px; border-radius: 6px; overflow-x: auto; margin: 10px 0;"><code>${q.code_snippet.replace(/</g, "&lt;").replace(/>/g, "&gt;")}</code></pre>` : ''}
                <ul class="options-list">
                    ${optionsHtml}
                </ul>
                <div class="explanation-panel">
                    <div class="explanation-title">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>
                        Detailed Logic
                    </div>
                    <div class="explanation-text">${parseSimpleMarkdown(q.explanation)}</div>
                </div>
            `;

            resultsContainer.appendChild(card);

            // Add interactivity logic for options
            const options = card.querySelectorAll('.option-item');
            const explanationPanel = card.querySelector('.explanation-panel');
            let answered = false;

            options.forEach(opt => {
                opt.addEventListener('click', () => {
                    if (answered) return; // Prevent multiple clicks
                    answered = true;

                    const isCorrect = opt.getAttribute('data-correct') === 'true';
                    
                    if (isCorrect) {
                        opt.classList.add('selected', 'correct');
                    } else {
                        opt.classList.add('selected', 'wrong');
                        // Highlight correct answer
                        options.forEach(o => {
                            if (o.getAttribute('data-correct') === 'true') {
                                o.classList.add('correct');
                                o.style.border = "1px solid var(--correct-border)";
                            }
                        });
                    }

                    // Show explanation smoothly
                    explanationPanel.classList.add('show');
                    
                    // Render KaTeX in explanation slightly after opening
                    setTimeout(() => {
                        renderMathInElement(explanationPanel, katexOptions);
                    }, 50);
                });
            });
        });

        // Trigger KaTeX rendering on the newly added container
        renderMathInElement(resultsContainer, katexOptions);
    }

    // Config for KaTeX auto-render extension
    const katexOptions = {
        delimiters: [
            {left: '$$', right: '$$', display: true},
            {left: '$', right: '$', display: false},
            {left: '\\(', right: '\\)', display: false},
            {left: '\\[', right: '\\]', display: true}
        ],
        throwOnError: false
    };
});
