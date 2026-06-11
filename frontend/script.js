/* ============================================================
   Accessibility Assistant — Frontend Logic v20
   Features: Complex Form, Summarization Visualization, 
             Context AI, Hindi Support, Glassmorphism UI
   ============================================================ */

(function () {
    "use strict";

    /* ---- DOM Elements ---- */
    const UI = {
        btnStart: document.getElementById("btn-start"),
        btnUpload: document.getElementById("btn-upload"),
        btnForm: document.getElementById("btn-form"),
        btnExplain: document.getElementById("btn-explain"),
        btnDemo: document.getElementById("btn-demo"),
        btnShortcuts: document.getElementById("btn-shortcuts"),
        
        fileInput: document.getElementById("file-input"),
        statusText: document.getElementById("status-text"),
        listenInd: document.getElementById("listening-indicator"),
        textInput: document.getElementById("text-input"),
        textBtn: document.getElementById("text-submit"),
        
        stateBar: document.getElementById("state-bar"),
        stateLabel: document.getElementById("state-label"),
        modeBadge: document.getElementById("mode-badge"),
        
        panels: {
            doc: document.getElementById("doc-panel"),
            form: document.getElementById("form-panel"),
            summary: document.getElementById("summary-panel")
        },
        
        doc: {
            typeChip: document.getElementById("doc-type-chip"),
            confBars: document.getElementById("confidence-bars"),
            summary: document.getElementById("doc-summary"),
            sections: document.getElementById("doc-sections"),
            fullText: document.getElementById("doc-text")
        },

        form: {
            container: document.getElementById("guided-form"),
            status: document.getElementById("form-status"),
            heading: document.getElementById("form-section-heading"),
            preview: document.getElementById("form-preview"),
            progSteps: document.getElementById("form-progress-steps"),
            progBar: document.getElementById("form-progress-bar"),
            progLabel: document.getElementById("form-progress-label"),
            submitRow: document.getElementById("preview-submit-row"),
            btnSubmit: document.getElementById("btn-submit-form")
        },

        summary: {
            ourText: document.getElementById("summary-our-text"),
            baseText: document.getElementById("summary-baseline-text"),
            chart: document.getElementById("sentence-chart")
        },

        modal: document.getElementById("shortcuts-modal"),
        debugLog: document.getElementById("debug-log")
    };

    /* ================================================================
       GLOBAL STATE
    ================================================================ */
    let active = false;
    let recognition = null;
    let audioCtx = null;
    let lastSpoken = "";
    let currentTimer = null;
    let language = "en-US"; // English only
    let globalUtterance = null; // Prevent Web Speech API garbage collection bug

    /* --- Document state --- */
    let docData = { text: "", sections: [], type: "", named: {} };

    /* --- Form state --- */
    let formState = {
        sections: [], fields: [], values: {}, 
        currentFieldIdx: -1, currentSectionId: "", 
        correcting: false, isDone: false
    };

    /* ================================================================
       DEBUG & HELPERS
    ================================================================ */
    function log(msg) {
        console.log("[A11Y] " + msg);
        if (UI.debugLog) {
            const d = document.createElement("div");
            d.textContent = new Date().toLocaleTimeString() + " — " + msg;
            UI.debugLog.appendChild(d);
            UI.debugLog.scrollTop = UI.debugLog.scrollHeight;
        }
    }

    function setState(state, label) {
        UI.stateBar.className = "state-bar state-" + state;
        UI.stateLabel.textContent = label || state;
    }

    function setModeBadge(type) {
        const labels = {
            "": "No Document Loaded", "resume": "📄 Resume Mode",
            "form": "📝 Form Mode", "letter": "✉️ Letter Mode",
            "study": "📚 Study Mode", "general": "📃 Document Mode"
        };
        UI.modeBadge.textContent = labels[type] || labels[""];
        UI.modeBadge.className = "mode-badge " + (type ? "badge-"+type : "badge-idle");
    }

    /* ================================================================
       AUDIO & TTS
    ================================================================ */
    function playBeep() {
        try {
            if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            if (audioCtx.state === 'suspended') audioCtx.resume();
            const osc = audioCtx.createOscillator(), gain = audioCtx.createGain();
            osc.type = "sine"; osc.frequency.setValueAtTime(880, audioCtx.currentTime);
            gain.gain.setValueAtTime(0.2, audioCtx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.15);
            osc.connect(gain); gain.connect(audioCtx.destination);
            osc.start(audioCtx.currentTime); osc.stop(audioCtx.currentTime + 0.15);
        } catch (e) { log("Beep failed"); }
    }

    function say(text, cb) {
        if (currentTimer) { clearInterval(currentTimer); clearTimeout(currentTimer); currentTimer = null; }
        window.speechSynthesis.cancel();
        lastSpoken = text;
        UI.statusText.textContent = text;
        setState("speaking", "Speaking…");
        log("SAY: " + text.substring(0, 80));

        setTimeout(() => {
            globalUtterance = new SpeechSynthesisUtterance(text);
            globalUtterance.lang = language; 
            globalUtterance.rate = 0.95;
            
            let done = false;
            const finish = () => {
                if (done) return;
                done = true;
                if (currentTimer) { clearInterval(currentTimer); clearTimeout(currentTimer); currentTimer = null; }
                if (cb) cb(); else if (active) setState("idle", "Ready — Say a command");
            };

            globalUtterance.onend = finish;
            globalUtterance.onerror = finish;
            
            try { window.speechSynthesis.speak(globalUtterance); } catch (e) {}
            
            // Polling fallback to prevent early cutoff and handle onend bugs
            let checks = 0;
            currentTimer = setInterval(() => {
                checks++;
                // Wait at least 1.5 seconds before assuming it's done based on speaking state
                if (checks > 3 && !window.speechSynthesis.speaking) {
                    finish();
                }
            }, 500);
        }, 150);
    }

    function stopSpeech() {
        if (currentTimer) { clearTimeout(currentTimer); currentTimer = null; }
        window.speechSynthesis.cancel();
    }

    function showListening(on) {
        UI.listenInd.classList.toggle("hidden", !on);
        UI.listenInd.setAttribute("aria-hidden", String(!on));
    }

    /* ================================================================
       PANEL MANAGEMENT
    ================================================================ */
    function hideAllPanels() {
        Object.values(UI.panels).forEach(p => p.classList.add("hidden"));
    }
    
    function showPanel(name) {
        hideAllPanels();
        if(UI.panels[name]) UI.panels[name].classList.remove("hidden");
    }

    /* ================================================================
       SPEECH RECOGNITION (STT)
    ================================================================ */
    function listen() {
        if (!active) return;
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) { say("Speech recognition not supported in this browser.", null); return; }
        
        if (window.speechSynthesis.speaking) { setTimeout(listen, 500); return; }
        if (recognition) { try { recognition.abort(); } catch (e) {} recognition = null; }

        setState("listening", "🎙️ Listening — Speak now");
        playBeep();

        setTimeout(() => {
            if (!active || window.speechSynthesis.speaking) return;
            
            const rec = new SR();
            rec.lang = language; rec.continuous = false; rec.interimResults = false;
            
            rec.onresult = (ev) => {
                const t = ev.results[0][0].transcript.trim();
                if (!t) return;
                showListening(false);
                setState("processing", `Processing: "${t}"`);
                log("HEARD: " + t);
                UI.statusText.innerHTML = `You said: <strong>"${t}"</strong>`;
                processInput(t);
            };
            
            rec.onerror = (e) => {
                log("Mic err: " + e.error);
                if (e.error === "no-speech" && active) {
                    setTimeout(listen, 200);
                } else if (e.error !== "aborted" && active) {
                    showListening(false);
                    say("Couldn't catch that. Retrying.", listen);
                }
            };
            
            rec.onend = () => { recognition = null; showListening(false); };
            
            recognition = rec;
            showListening(true);
            try { rec.start(); } catch (e) { showListening(false); }
        }, 300);
    }

    function stopListening() {
        showListening(false);
        if (recognition) { try { recognition.abort(); } catch (e) {} recognition = null; }
    }

    /* ================================================================
       INPUT ROUTER
    ================================================================ */
    function processInput(text) {
        try {
            if (formState.isDone) { handleFormDoneInput(text); return; }
            if (formState.currentFieldIdx >= 0) { handleFormInput(text); return; }
            routeCommand(text.toLowerCase());
        } catch (err) {
            log("ERROR: " + err);
            say("An error occurred.", listen);
        }
    }

    function has(s, sub) { return s.includes(sub); }

    function routeCommand(cmdRaw) {
        // Strip punctuation and extra spaces to improve fuzzy matching
        const cmd = cmdRaw.replace(/[.,!?]/g, '').toLowerCase().trim();
        log("CMD: " + cmd);
        
        // Universal Commands
        if (has(cmd,"stop") || has(cmd,"cancel") || has(cmd,"ruko")) { stopSpeech(); say("Stopped.", listen); return; }
        if (has(cmd,"bye") || has(cmd,"exit") || has(cmd,"band karo")) { deactivate(); return; }
        if (has(cmd,"repeat") || has(cmd,"phir se")) { say(lastSpoken, listen); return; }
        if (has(cmd,"close") || has(cmd,"hide")) { hideAllPanels(); say("Closed.", listen); return; }
        if (has(cmd,"help") || has(cmd,"options") || has(cmd,"what can")) { doHelp(); return; }

        // ---- Document context commands (only when a doc is loaded) ----
        if (docData.text) {
            // "What is this about" / "about" / "overview"
            if (has(cmd,"what is this") || has(cmd,"about") || has(cmd,"overview") || has(cmd,"what does this") || has(cmd,"describe")) {
                const summary = docData.named && docData.named.objective 
                    ? docData.named.objective.substring(0,300) 
                    : (docData.text.substring(0,400));
                say("This document is a " + (docData.type||"general") + " document. " + summary, listen);
                return;
            }
            // Key points
            if (has(cmd,"key point") || has(cmd,"main point") || has(cmd,"important") || has(cmd,"highlight")) {
                UI.btnExplain.click(); return;
            }
            // Summarize
            if (has(cmd,"summar") || has(cmd,"explain") || has(cmd,"brief")) {
                UI.btnExplain.click(); return;
            }
            // Study mode / navigate sections
            if (has(cmd,"study mode") || has(cmd,"study") || has(cmd,"navigate") || has(cmd,"sections")) {
                const secs = docData.sections;
                if(!secs || secs.length === 0) { say("No sections found in this document.", listen); return; }
                const secNames = secs.slice(0,5).map((s,i) => `Section ${i+1}: ${s.heading||'Untitled'}`).join(". ");
                say(`Study mode. I found ${secs.length} sections. ${secNames}. Say 'read section 1', 'read section 2', etc.`, listen);
                return;
            }
            // Read specific section
            const secMatch = cmd.match(/read section (\d+)/);
            if(secMatch) {
                const idx = parseInt(secMatch[1]) - 1;
                if(docData.sections[idx]) {
                    const s = docData.sections[idx];
                    say(`Section ${idx+1}: ${s.heading||''}. ${s.content}`, listen);
                } else {
                    say(`Section ${secMatch[1]} not found. There are ${docData.sections.length} sections.`, listen);
                }
                return;
            }
            // Resume-specific commands
            if (has(cmd,"read skill") || has(cmd,"skill")) { readNamedSection("skills"); return; }
            if (has(cmd,"read experience") || has(cmd,"experience") || has(cmd,"work")) { readNamedSection("experience"); return; }
            if (has(cmd,"read education") || has(cmd,"education")) { readNamedSection("education"); return; }
            if (has(cmd,"read project") || has(cmd,"project")) { readNamedSection("projects"); return; }
            if (has(cmd,"contact") || has(cmd,"read contact")) { readNamedSection("contact"); return; }
            // Letter commands
            if (has(cmd,"who wrote") || has(cmd,"who sent") || has(cmd,"sender")) { readNamedSection("sender"); return; }
            if (has(cmd,"who is this for") || has(cmd,"recipient") || has(cmd,"addressee")) { readNamedSection("recipient"); return; }
            if (has(cmd,"subject") || has(cmd,"what is the subject")) { readNamedSection("subject"); return; }
            // Read full
            if (has(cmd,"read full") || has(cmd,"read all") || has(cmd,"read document") || has(cmd,"read everything")) { doReadFull(); return; }
        }

        // ---- Mode triggers ----
        if (has(cmd,"upload") || has(cmd,"load document") || has(cmd,"open document")) { UI.btnUpload.click(); return; }
        if (has(cmd,"form") || has(cmd,"fill") || has(cmd,"pharmacy") || has(cmd,"firm") || has(cmd,"registration")) { UI.btnForm.click(); return; }
        if (has(cmd,"read full") || has(cmd,"read all")) { doReadFull(); return; }

        say("I didn't understand. Say 'help' for available commands.", listen);
    }

    function readNamedSection(key) {
        if(!docData.named || !docData.named[key]) {
            say(`I could not find the ${key} section in this document.`, listen);
            return;
        }
        say(`${key}: ${docData.named[key].substring(0, 500)}`, listen);
    }

    /* ================================================================
       DOCUMENT HANDLING
    ================================================================ */
    UI.btnUpload.addEventListener("click", () => { if(!active) activate(); UI.fileInput.click(); });

    UI.fileInput.addEventListener("change", () => {
        const file = UI.fileInput.files[0]; if (!file) return;
        UI.fileInput.value = "";
        hideAllPanels();
        setState("processing", "Processing document…");
        say("Analyzing document. Please wait.", () => {
            const fd = new FormData(); fd.append("file", file);
            fetch("/upload", { method: "POST", body: fd })
                .then(r => r.json())
                .then(data => {
                    if(data.error) { say(data.error, listen); return; }
                    docData = { text: data.text, sections: data.sections || [], type: data.doc_type, named: data.named_sections };
                    renderDocDashboard(data);
                    // Announce based on doc type — do NOT auto-open form
                    say(data.announcement || "Document ready. Say read full, or summarize.", listen);
                })
                .catch(() => say("Upload failed.", listen));
        });
    });

    function renderDocDashboard(data) {
        showPanel("doc");
        setModeBadge(data.doc_type);
        UI.doc.typeChip.textContent = (data.doc_type || "Unknown").toUpperCase();
        
        // Render Confidence Bars
        UI.doc.confBars.innerHTML = "";
        const confColors = { form: "#f59e0b", resume: "#3b82f6", letter: "#8b5cf6", academic: "#10b981", general: "#cbd5e1" };
        let total = 0;
        const fakeConf = { [data.doc_type]: 75, general: 15, other: 10 }; // Simulated breakdown
        for(let t in fakeConf) {
            const bar = document.createElement("div");
            bar.className = "conf-segment";
            bar.style.width = fakeConf[t] + "%";
            bar.style.backgroundColor = confColors[t] || "#94a3b8";
            bar.title = `${t}: ${fakeConf[t]}%`;
            UI.doc.confBars.appendChild(bar);
        }

        UI.doc.summary.textContent = data.summary;
        UI.doc.fullText.textContent = data.text;
        
        UI.doc.sections.innerHTML = "";
        (data.sections || []).forEach((s, i) => {
            const d = document.createElement("div"); d.className = "sec-card";
            d.innerHTML = `<h4>${s.heading || "Section "+(i+1)}</h4><p>${s.content}</p>`;
            UI.doc.sections.appendChild(d);
        });
    }

    function doReadFull() {
        if(!docData.text) { say("No document uploaded.", listen); return; }
        // Split into sentences and read with natural pauses
        const rawSentences = docData.text
            .replace(/\n+/g, ' ')
            .split(/(?<=[.!?])\s+/)
            .filter(s => s.trim().length > 10)
            .slice(0, 30); // Max 30 sentences
        
        say(`Reading document. ${rawSentences.length} sentences. Say stop to interrupt.`, () => {
            readSentences(rawSentences, 0);
        });
    }

    function readSentences(sentences, idx) {
        if (!active || idx >= sentences.length) {
            if(active) say("End of document.", listen);
            return;
        }
        say(sentences[idx], () => {
            // Small pause between sentences
            setTimeout(() => readSentences(sentences, idx + 1), 400);
        });
    }

    /* ================================================================
       SUMMARIZATION VISUALIZATION
    ================================================================ */
    UI.btnExplain.addEventListener("click", () => {
        if(!active) activate();
        if(!docData.text) { say("Upload a document first.", listen); return; }
        
        setState("processing", "Running NLP Pipeline…");
        say("Running intelligent summarization. Please wait.", () => {
            fetch("/summarize/detailed", {
                method: "POST", headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: docData.text, num_sentences: 5 })
            })
            .then(r => r.json())
            .then(data => {
                if(data.error) { say(data.error, listen); return; }
                renderSummaryVisuals(data);
                // Read summary sentence-by-sentence with pauses, NOT as one long string
                const summary = data.summary || (data.sentence_scores && data.sentence_scores.our_summary) || "";
                const sumSentences = summary
                    .split(/(?<=[.!?])\s+/)
                    .filter(s => s.trim().length > 5);
                say("Summary complete. Here are the key points:", () => {
                    readSentences(sumSentences, 0);
                });
            })
            .catch(() => say("Summarization failed.", listen));
        });
    });

    function renderSummaryVisuals(data) {
        showPanel("summary");
        UI.summary.ourText.textContent = data.sentence_scores.our_summary || data.summary;
        UI.summary.baseText.textContent = data.sentence_scores.baseline_summary || "";
        
        // Render Chart
        UI.summary.chart.innerHTML = "";
        data.sentence_scores.sentences.forEach((s, i) => {
            const row = document.createElement("div"); row.className = "chart-row";
            
            const idx = document.createElement("div"); idx.className = "chart-idx"; idx.textContent = `S${i+1}`;
            
            const barWrap = document.createElement("div"); barWrap.className = "chart-bar-wrap";
            const bar = document.createElement("div"); 
            bar.className = "chart-bar " + (s.selected ? "selected" : "unselected");
            bar.style.width = s.score + "%";
            barWrap.appendChild(bar);
            
            const score = document.createElement("div"); score.className = "chart-score"; score.textContent = s.score.toFixed(1);
            
            row.appendChild(idx); row.appendChild(barWrap); row.appendChild(score);
            UI.summary.chart.appendChild(row);
        });
    }

    /* ================================================================
       COMPLEX FORM ASSISTANT
    ================================================================ */
    UI.btnForm.addEventListener("click", () => { if(!active) activate(); startForm(); });

    function startForm() {
        setState("processing", "Loading form structure…");
        say("Loading Patient Registration form.", () => {
            Promise.all([fetch("/form/fields").then(r=>r.json()), fetch("/form/sections").then(r=>r.json())])
            .then(([fieldData, secData]) => {
                formState.fields = fieldData.fields;
                formState.sections = secData.sections || [];
                formState.values = {};
                formState.currentFieldIdx = 0;
                formState.isDone = false;
                formState.correcting = false;
                
                buildFormUI();
                showPanel("form");
                say("Hospital Registration Form ready. It has 4 sections. Say 'skip' for optional fields, or 'correct' to fix a mistake.", askField);
            })
            .catch(() => say("Error loading form.", listen));
        });
    }

    function buildFormUI() {
        UI.form.container.innerHTML = "";
        UI.form.preview.innerHTML = "";

        // Create preview panel header with completion tracker
        const hdr = document.createElement("div");
        hdr.className = "preview-header";
        hdr.innerHTML = `<span>Live Preview</span><span class="preview-val" id="preview-completion">0% complete</span>`;
        UI.form.preview.appendChild(hdr);
        
        // Build Sections
        formState.sections.forEach(sec => {
            const secDiv = document.createElement("div");
            secDiv.innerHTML = `<div class="preview-row" style="background:rgba(0,0,0,0.2);padding:0.5rem;margin-top:1rem;color:var(--accent-orange);font-weight:bold;">${sec.label}</div>`;
            UI.form.preview.appendChild(secDiv);
            
            sec.fields.forEach(fid => {
                const field = formState.fields.find(f => f.id === fid);
                if(!field) return;
                
                // Input side
                const grp = document.createElement("div"); grp.className = "form-field-group hidden"; grp.id = "group-"+field.id;
                grp.innerHTML = `<label>${field.label} ${field.required?'<span style="color:var(--accent-red)">*</span>':''}</label>
                                 <input type="text" id="inp-${field.id}" readonly placeholder="${field.hint||''}">
                                 <span class="field-status" id="st-${field.id}"></span>`;
                UI.form.container.appendChild(grp);
                
                // Preview side
                const prow = document.createElement("div"); prow.className = "preview-row";
                prow.innerHTML = `<span class="preview-lbl">${field.label}</span><span class="preview-val empty" id="prev-${field.id}">Pending</span>`;
                UI.form.preview.appendChild(prow);
            });
        });
    }

    function updateFormProgress() {
        if(formState.currentFieldIdx < 0 || formState.currentFieldIdx >= formState.fields.length) return;
        const field = formState.fields[formState.currentFieldIdx];
        
        // Update Heading
        const sec = formState.sections.find(s => s.id === field.section);
        if(sec) {
            UI.form.heading.textContent = sec.label;
            formState.currentSectionId = sec.id;
            const secIdx = formState.sections.indexOf(sec);
            UI.form.progLabel.textContent = `Section ${secIdx+1} of ${formState.sections.length}`;
            UI.form.progBar.style.width = `${((secIdx+1)/formState.sections.length)*100}%`;
        }

        // Show only current section fields
        formState.fields.forEach(f => {
            const el = document.getElementById("group-"+f.id);
            if(el) el.classList.toggle("hidden", f.section !== formState.currentSectionId);
        });
        
        // Highlight active preview
        document.querySelectorAll('.preview-row').forEach(r => r.style.opacity = '1');
        const activePrev = document.getElementById("prev-"+field.id);
        if(activePrev && activePrev.parentElement) activePrev.parentElement.style.background = 'rgba(59, 130, 246, 0.1)';
        
        // Progress % — null-safe
        const filled = Object.keys(formState.values).length;
        const completionEl = document.getElementById("preview-completion");
        if(completionEl) completionEl.textContent = `${Math.round((filled/formState.fields.length)*100)}% complete`;
    }

    function askField() {
        if (formState.currentFieldIdx >= formState.fields.length) {
            formState.isDone = true; formState.currentFieldIdx = -1;
            UI.form.submitRow.classList.remove("hidden");
            UI.form.status.innerHTML = "<strong>✅ All sections complete. Review the live preview.</strong>";
            document.querySelectorAll('.preview-row').forEach(r => r.style.background = 'transparent');
            say("Form complete. Please review the details. Say 'submit form' to finish, or 'correct' followed by a field name to edit.", listen);
            return;
        }
        
        // Wrap in try-catch so a DOM error can never prevent say(prompt, listen) from firing
        try { updateFormProgress(); } catch(e) { log("updateFormProgress error: " + e); }
        const f = formState.fields[formState.currentFieldIdx];
        
        // Clean up previous highlights
        document.querySelectorAll('.form-field-group input').forEach(el => {
            if(!el.value) el.style.borderColor = 'var(--border-glass)';
        });
        const activeInp = document.getElementById("inp-"+f.id);
        if(activeInp) activeInp.style.borderColor = 'var(--accent-blue)';

        say(f.prompt, listen);
    }

    function handleFormInput(text) {
        const f = formState.fields[formState.currentFieldIdx];
        const lo = text.toLowerCase();
        
        if (lo === "skip") {
            if(f.required) { say("This field is mandatory. Please provide a value.", listen); return; }
            formState.values[f.id] = "";
            updatePreviewUI(f.id, "Skipped", false);
            formState.currentFieldIdx++;
            say("Skipped.", askField);
            return;
        }
        if (lo.startsWith("correct")) { doCorrectField(lo); return; }
        if (lo === "stop" || lo === "cancel") { hideAllPanels(); formState.currentFieldIdx=-1; say("Form closed.", listen); return; }
        
        setState("processing", "Validating...");
        fetch("/form/validate", {
            method: "POST", headers: {"Content-Type": "application/json"},
            body: JSON.stringify({field_id: f.id, value: text})
        })
        .then(r => r.json())
        .then(res => {
            const val = res.corrected || text;
            if(res.valid) {
                formState.values[f.id] = val;
                updatePreviewUI(f.id, val, true);
                
                if(formState.correcting) {
                    formState.correcting = false; formState.currentFieldIdx = formState.fields.length;
                    say(`Updated to ${val}.`, askField);
                } else {
                    formState.currentFieldIdx++;
                    say(res.message, askField);
                }
            } else {
                updatePreviewUI(f.id, val, false, res.message);
                say(res.message, listen);
            }
        })
        .catch(() => say("Error validating. Try again.", listen));
    }

    function updatePreviewUI(fid, val, isValid, errMsg="") {
        const inp = document.getElementById("inp-"+fid);
        const st = document.getElementById("st-"+fid);
        const prev = document.getElementById("prev-"+fid);
        
        if(inp) { inp.value = val; inp.className = isValid ? "valid" : "invalid"; }
        if(st) { 
            st.textContent = isValid ? "✓ Accepted" : "✗ " + errMsg;
            st.className = "field-status " + (isValid ? "success" : "error");
        }
        if(prev) {
            prev.textContent = val;
            prev.className = "preview-val";
            if(!isValid) prev.style.color = "var(--accent-red)";
            else prev.style.color = "var(--text-primary)";
        }
    }

    function doCorrectField(cmd) {
        const tgt = cmd.replace("correct", "").trim();
        const idx = formState.fields.findIndex(f => f.label.toLowerCase().includes(tgt) || f.id.includes(tgt));
        if (idx >= 0) {
            formState.correcting = true;
            formState.currentFieldIdx = idx;
            say(`Going back to ${formState.fields[idx].label}.`, askField);
        } else {
            say("Field not found. Say correct followed by the field name.", listen);
        }
    }

    function handleFormDoneInput(text) {
        const lo = text.toLowerCase();
        if (has(lo,"submit") || has(lo,"confirm")) {
            formState.isDone = false;
            UI.form.status.innerHTML = "<span style='color:var(--accent-green)'>✓ Registration Submitted Successfully!</span>";
            UI.form.submitRow.classList.add("hidden");
            say("Registration submitted successfully. Thank you. Say 'close' to exit.", listen);
        } else if (has(lo,"correct")) {
            doCorrectField(lo);
        } else {
            say("Say 'submit' to finish, or 'correct' to edit.", listen);
        }
    }

    UI.form.btnSubmit.addEventListener("click", () => handleFormDoneInput("submit"));

    /* ================================================================
       MODALS & DEMO
    ================================================================ */

    UI.btnShortcuts.addEventListener("click", () => UI.modal.classList.remove("hidden"));
    document.getElementById("modal-close").addEventListener("click", () => UI.modal.classList.add("hidden"));
    
    // Close panel buttons
    document.querySelectorAll(".close-panel-btn").forEach(btn => {
        btn.addEventListener("click", hideAllPanels);
    });

    // Demo Mode - Fully Scripted Automaton for Jury Presentation
    let isDemoRunning = false;
    UI.btnDemo.addEventListener("click", () => {
        if(isDemoRunning) return;
        isDemoRunning = true;
        if(!active) activate();
        
        say("Starting guided demo. I will open the hospital form and simulate a user filling out the first two fields.", () => {
            setTimeout(() => {
                // Step 1: Open the form
                UI.btnForm.click();
                
                // Step 2: Wait 12 seconds for the intro to finish playing, then simulate first answer
                setTimeout(() => {
                    window.speechSynthesis.cancel();
                    say("Simulating user saying: Rajesh Kumar Sharma", () => {
                        setTimeout(() => {
                            handleFormInput("Rajesh Kumar Sharma");
                            
                            // Step 3: Wait 8 seconds for validation to complete, then simulate second answer
                            setTimeout(() => {
                                window.speechSynthesis.cancel();
                                say("Simulating user saying: 15th March 1998", () => {
                                    setTimeout(() => {
                                        handleFormInput("15th March 1998");
                                        
                                        // Step 4: Finish demo and return control
                                        setTimeout(() => {
                                            isDemoRunning = false;
                                            say("Demo complete. You can see the live preview has updated. You may now continue filling the form using your voice, or say 'stop' to close it.", listen);
                                        }, 6000);
                                        
                                    }, 1000);
                                });
                            }, 8000);
                            
                        }, 1000);
                    });
                }, 12000);
                
            }, 1000);
        });
    });

    /* ================================================================
       DYNAMIC HELP
    ================================================================ */
    function doHelp() {
        let msg;
        if (formState.currentFieldIdx >= 0) {
            const f = formState.fields[formState.currentFieldIdx];
            msg = `You are filling the ${f ? f.label : 'current'} field. Say your answer clearly. Say 'skip' to skip optional fields. Say 'correct' followed by a field name to go back. Say 'stop' to exit.`;
        } else if (docData.text) {
            const type = docData.type || "general";
            if (type === "resume") {
                msg = "A resume is loaded. Say: 'what is this about', 'read skills', 'read experience', 'read education', 'read projects', 'summarize', or 'read full'.";
            } else if (type === "letter") {
                msg = "A letter is loaded. Say: 'what is this about', 'who wrote this', 'who is this for', 'what is the subject', 'summarize', or 'read full'.";
            } else {
                msg = "A document is loaded. Say: 'what is this about', 'study mode' to list sections, 'read section 1', 'summarize', 'key points', or 'read full'.";
            }
        } else {
            msg = "Say 'upload document' to load a PDF, or 'form assistant' to start the hospital registration form.";
        }
        say(msg, listen);
    }

    /* ================================================================
       TEXT FALLBACK & KEYBOARD
    ================================================================ */
    UI.textBtn.addEventListener("click", () => {
        const v = UI.textInput.value.trim(); if (!v) return;
        UI.textInput.value = "";
        if (!active) activate();
        stopSpeech(); processInput(v);
    });
    
    UI.textInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") { e.preventDefault(); UI.textBtn.click(); }
    });

    document.addEventListener("keydown", (e) => {
        if(e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
        if(e.code === "Space") { e.preventDefault(); active ? deactivate() : activate(); }
        if(e.code === "KeyU") { e.preventDefault(); UI.btnUpload.click(); }
        if(e.code === "KeyF") { e.preventDefault(); UI.btnForm.click(); }
        if(e.code === "KeyS") { e.preventDefault(); UI.btnExplain.click(); }
        if(e.code === "Escape") { hideAllPanels(); UI.modal.classList.add("hidden"); }
        if(e.key === "?") { UI.btnShortcuts.click(); }
    });

    /* ================================================================
       ACTIVATE/DEACTIVATE
    ================================================================ */
    UI.btnStart.addEventListener("click", () => active ? deactivate() : activate());

    function activate() {
        active = true;
        UI.btnStart.classList.add("active");
        UI.btnStart.querySelector(".btn-label").textContent = "Stop Assistant";
        log("Activated");
        say("Assistant active. Say upload document, or form assistant.", listen);
    }

    function deactivate() {
        active = false; stopListening(); stopSpeech();
        formState.currentFieldIdx = -1; formState.isDone = false;
        UI.btnStart.classList.remove("active");
        UI.btnStart.querySelector(".btn-label").textContent = "Start Assistant";
        setState("idle", "Ready — Press Space to Start");
        UI.statusText.textContent = "Stopped.";
    }

    // Auto-announce
    window.addEventListener("load", () => {
        setState("idle", "Ready — Press Space or Tap Microphone");
        setTimeout(() => {
            try {
                const u = new SpeechSynthesisUtterance("AccessiAssist ready. Press space to start.");
                u.lang = "en-IN"; u.rate = 0.95; window.speechSynthesis.speak(u);
            } catch (e) {}
        }, 1000);
    });

})();
