const app = document.getElementById('app');

let ws = null;
let currentMatchId = null;
let currentUser = null;

function renderLogin(error = '') {
    app.innerHTML = `
        <div class="glass-container">
            <h1>Padel Scoreboard</h1>
            <h2>Login</h2>
            ${error ? `<div class="error">${error}</div>` : ''}
            <input type="text" id="username" placeholder="Username" />
            <input type="password" id="password" placeholder="Password" />
            <button id="loginBtn">Login</button>
            <div class="toggle-link" id="goRegister">Don't have an account? Register</div>
        </div>
    `;

    document.getElementById('loginBtn').addEventListener('click', async () => {
        const u = document.getElementById('username').value;
        const p = document.getElementById('password').value;
        const res = await fetch('/api/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username: u, password: p})
        });
        if(res.ok) {
            currentUser = u;
            renderDashboard();
        } else {
            renderLogin('Invalid credentials');
        }
    });

    document.getElementById('goRegister').addEventListener('click', () => renderRegister());
}

function renderRegister(error = '') {
    app.innerHTML = `
        <div class="glass-container">
            <h1>Padel Scoreboard</h1>
            <h2>Register</h2>
            ${error ? `<div class="error">${error}</div>` : ''}
            <input type="text" id="username" placeholder="Username" />
            <input type="password" id="password" placeholder="Password" />
            <button id="regBtn">Create Account</button>
            <div class="toggle-link" id="goLogin">Already have an account? Login</div>
        </div>
    `;

    document.getElementById('regBtn').addEventListener('click', async () => {
        const u = document.getElementById('username').value;
        const p = document.getElementById('password').value;
        const res = await fetch('/api/register', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username: u, password: p})
        });
        if(res.ok) {
            renderLogin('Account created! Please login.');
        } else {
            renderRegister('Username already exists');
        }
    });

    document.getElementById('goLogin').addEventListener('click', () => renderLogin());
}

function renderDashboard() {
    app.innerHTML = `
        <div class="glass-container">
            <h1>Welcome, ${currentUser}</h1>
            <button id="createMatchBtn">Create New Match</button>
            <h2 style="margin: 2rem 0 1rem;">Or Join Existing</h2>
            <input type="text" id="matchCode" placeholder="Enter Match Code" style="text-align: center; font-size: 1.5rem; letter-spacing: 2px;" />
            <button class="secondary" id="joinBtn">Join Match</button>
        </div>
    `;

    document.getElementById('createMatchBtn').addEventListener('click', async () => {
        const res = await fetch('/api/matches', {method: 'POST'});
        const data = await res.json();
        joinMatch(data.match_id);
    });

    document.getElementById('joinBtn').addEventListener('click', () => {
        const code = document.getElementById('matchCode').value.trim();
        if(code) joinMatch(code);
    });
}

function joinMatch(matchId) {
    currentMatchId = matchId;
    
    // Connect WebSocket
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${protocol}//${window.location.host}/ws/${matchId}`);
    
    ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        if (message.type === 'state') {
            renderScoreboard(message.data);
        }
    };
    
    ws.onclose = () => {
        alert("Disconnected from match");
        renderDashboard();
    };
}

function renderScoreboard(state) {
    app.innerHTML = `
        <div class="glass-container">
            <div class="match-header">
                <div>Match Code: <strong>${state.match_id}</strong></div>
                ${state.winner ? `<div style="color:var(--accent)">Winner: Team ${state.winner}</div>` : ''}
            </div>
            
            <div class="scoreboard">
                ${[1, 2].map(team => `
                    <div class="team-row">
                        <div class="team-name">Team ${team}</div>
                        <div class="score-stats">
                            <div class="stat-group">
                                <span class="stat-label">Sets</span>
                                <span class="stat-value">${state.sets[team]}</span>
                            </div>
                            <div class="stat-group">
                                <span class="stat-label">Games</span>
                                <span class="stat-value">${state.games[team]}</span>
                            </div>
                            <div class="stat-group">
                                <span class="stat-label">${state.tiebreak ? 'TB' : 'Pts'}</span>
                                <span class="stat-value point-value">${state.tiebreak ? state.tiebreak_points[team] : state.points[team]}</span>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>

            ${!state.winner ? `
                <div class="point-buttons">
                    <button class="point-btn" onclick="addPoint(1)">+ Team 1</button>
                    <button class="point-btn" onclick="addPoint(2)">+ Team 2</button>
                </div>
            ` : '<button onclick="renderDashboard()" style="margin-top: 2rem">Back to Dashboard</button>'}
        </div>
    `;
}

window.addPoint = (team) => {
    if(ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'add_point', team }));
    }
};

// Start
renderLogin();
