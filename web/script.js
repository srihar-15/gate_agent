let currentSelection = {};

function show(id) {
    document.querySelectorAll('section').forEach(el => el.classList.add('hidden'));
    document.getElementById(id).classList.remove('hidden');
}

async function startSession() {
    const min = document.getElementById('minutes-input').value;
    if (!min) return;

    document.getElementById('status-indicator').innerText = "CALCULATING TACTICS...";

    // 1. Get Plan
    const res = await fetch('/api/plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ minutes: parseInt(min) })
    });

    const data = await res.json();
    currentSelection = data.selection;

    // Update UI
    document.getElementById('topic-primary').innerText = currentSelection.primary.name;
    document.getElementById('topic-revision').innerText = currentSelection.revision.name;
    document.getElementById('topic-problem').innerText = currentSelection.problem_solving.name;

    document.getElementById('plan-text').innerText = data.plan;

    show('stage-plan');
    document.getElementById('status-indicator').innerText = "EXECUTION MODE";
}

async function startTestPhase() {
    if (!confirm("Are you sure you studied? The agent knows if you lie.")) return;

    document.getElementById('status-indicator').innerText = "GENERATING EXAM...";
    show('stage-test');

    try {
        const res = await fetch('/api/test/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ selection: currentSelection })
        });

        if (!res.ok) {
            const err = await res.text();
            throw new Error(`Server Error: ${err}`);
        }

        const data = await res.json();
        document.getElementById('questions-box').innerText = data.questions;
        document.getElementById('status-indicator').innerText = "EXAM IN PROGRESS";
    } catch (e) {
        alert("FAILED TO GENERATE TEST: " + e.message);
        console.error(e);
        document.getElementById('status-indicator').innerText = "ERROR";
    }
}

async function submitTest() {
    const answers = document.getElementById('answer-input').value;
    const questions = document.getElementById('questions-box').innerText;

    document.getElementById('status-indicator').innerText = "AUDITING PERFORMANCE...";

    try {
        const res = await fetch('/api/test/submit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                selection: currentSelection,
                questions: questions,
                answers: answers
            })
        });

        if (!res.ok) {
            throw new Error(await res.text());
        }

        const data = await res.json();
        document.getElementById('result-status').innerText = data.status;
        document.getElementById('result-detail').innerText = data.evaluation;

        show('stage-result');
        document.getElementById('status-indicator').innerText = "SESSION COMPLETE";
    } catch (e) {
        alert("Submission Failed: " + e.message);
    }
}

async function viewHistory() {
    show('stage-history');
    document.getElementById('history-box').innerText = "Loading logs...";

    try {
        const res = await fetch('/api/history');
        const data = await res.json();

        if (data.length === 0) {
            document.getElementById('history-box').innerText = "No history found. Start working.";
            return;
        }

        let html = "";
        data.forEach(log => {
            html += `[${log.date}] ${log.status} - Primary: ${log.topic_primary}\n`;
        });
        document.getElementById('history-box').innerText = html;

    } catch (e) {
        document.getElementById('history-box').innerText = "Error loading history.";
    }
}
