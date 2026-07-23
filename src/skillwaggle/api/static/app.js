document.addEventListener('DOMContentLoaded', () => {
    const tabs = document.querySelectorAll('nav li');
    const tabContents = document.querySelectorAll('.tab-content');
    const pageTitle = document.getElementById('page-title');
    const searchInput = document.getElementById('search-input');

    // Tab Switching Logic
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const tabId = tab.getAttribute('data-tab');

            // UI updates
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');

            tabContents.forEach(content => {
                content.classList.remove('active');
                if (content.id === `${tabId}-view`) {
                    content.classList.add('active');
                }
            });

            // Title Update
            pageTitle.innerText = tab.querySelector('span:last-child').innerText;

            // Load content if needed
            if (tabId === 'skills') loadSkills();
            if (tabId === 'clients') loadClients();
            if (tabId === 'status') loadStatus();
        });
    });

    // Skills Search
    searchInput.addEventListener('input', (e) => {
        const query = e.target.value.toLowerCase();
        const cards = document.querySelectorAll('.card');
        cards.forEach(card => {
            const name = card.querySelector('h3').innerText.toLowerCase();
            const desc = card.querySelector('p').innerText.toLowerCase();
            if (name.includes(query) || desc.includes(query)) {
                card.style.display = 'block';
            } else {
                card.style.display = 'none';
            }
        });
    });

    function escapeHtml(str) {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    function renderBadge(text, cls) {
        return `<span class="badge ${cls}">${escapeHtml(text)}</span>`;
    }

    async function toggleInstall(skillName, isInstalled) {
        const action = isInstalled ? 'uninstall' : 'install';
        try {
            const response = await fetch(`/api/skills/${encodeURIComponent(skillName)}/${action}`, {
                method: 'POST',
            });
            if (response.ok) {
                loadSkills();
            }
        } catch (error) {
            console.error(`Failed to ${action} skill:`, error);
        }
    }

    // Content Loading
    async function loadSkills() {
        const grid = document.getElementById('skills-grid');
        grid.innerHTML = '<div class="loading-state">Scanning Skillwaggle...</div>';

        try {
            const response = await fetch('/api/skills');
            const skills = await response.json();

            if (response.status === 503) {
                grid.innerHTML = `<div class="empty-state">${escapeHtml(skills.error || 'No hub registered.')} </div>`;
                return;
            }

            if (skills.length === 0) {
                grid.innerHTML = '<div class="empty-state">No skills found in the Hub.</div>';
                return;
            }

            grid.innerHTML = skills.map(skill => {
                const version = skill.version ? renderBadge(`v${skill.version}`, 'badge-version') : '';
                const author = skill.author ? renderBadge(skill.author, 'badge-author') : '';
                const runtimes = (skill.runtimes || []).map(r => renderBadge(r, 'badge-runtime')).join('');
                const deps = skill.dependencies || {};
                const depList = Object.entries(deps)
                    .filter(([_, v]) => v && (Array.isArray(v) ? v.length > 0 : true))
                    .map(([eco, pkgs]) => renderBadge(`${eco}: ${Array.isArray(pkgs) ? pkgs.join(', ') : pkgs}`, 'badge-dep'))
                    .join('');

                const installed = skill.installed;
                const installedClass = installed ? 'card-installed' : '';
                const btnClass = installed ? 'btn-uninstall' : 'btn-install';
                const btnText = installed ? 'Uninstall' : 'Install';
                const installedBadge = installed ? '<span class="badge badge-installed">Installed</span>' : '';
                const skillName = skill.path.split('/').pop();

                return `
                    <div class="card glass ${installedClass}">
                        <div class="card-header">
                            <h3>${escapeHtml(skill.name)}</h3>
                            <div class="badges">${installedBadge}${version}${author}</div>
                        </div>
                        <p>${escapeHtml(skill.description || 'No description available.')}</p>
                        <div class="card-meta">
                            ${runtimes ? `<div class="meta-row">${runtimes}</div>` : ''}
                            ${depList ? `<div class="meta-row">${depList}</div>` : ''}
                        </div>
                        <div class="card-footer">
                            <span class="path">${escapeHtml(skill.path)}</span>
                            <button class="btn-skill ${btnClass}" onclick="window.__toggleInstall('${escapeHtml(skillName)}', ${installed})">${btnText}</button>
                        </div>
                    </div>
                `;
            }).join('');
        } catch (error) {
            grid.innerHTML = '<div class="error-state">Failed to load skills.</div>';
        }
    }

    // Expose toggle function globally for onclick handlers
    window.__toggleInstall = toggleInstall;

    async function loadClients() {
        const list = document.getElementById('clients-list');
        list.innerHTML = '<div class="loading-state">Gathering guidelines...</div>';

        try {
            const response = await fetch('/api/clients');
            const clients = await response.json();

            list.innerHTML = clients.map(client => `
                <div class="card glass" style="margin-bottom: 1rem;">
                    <h3>${escapeHtml(client.id.toUpperCase())}</h3>
                    <span class="path">hub/metadata/clients/${escapeHtml(client.file)}</span>
                </div>
            `).join('');
        } catch (error) {
            list.innerHTML = '<div class="error-state">Failed to load clients.</div>';
        }
    }

    async function loadStatus() {
        const info = document.getElementById('status-info');

        try {
            const [statusRes, syncRes] = await Promise.all([
                fetch('/api/status'),
                fetch('/api/sync-status')
            ]);
            const status = await statusRes.json();
            const sync = await syncRes.json();

            let syncHtml = '';
            if (sync.synced) {
                syncHtml = `
                    <div class="status-info-item">
                        <label>Last Sync</label>
                        <div class="glass">${escapeHtml(sync.timestamp)}</div>
                    </div>
                    <div class="status-info-item">
                        <label>Synced Commit</label>
                        <div class="glass">${escapeHtml(sync.commit ? sync.commit.substring(0, 8) : 'unknown')}</div>
                    </div>
                `;
            } else {
                syncHtml = `
                    <div class="status-info-item">
                        <label>Sync Status</label>
                        <div class="glass">Not synced yet. Run <code>skillwaggle sync</code> to sync.</div>
                    </div>
                `;
            }

            info.innerHTML = `
                <div class="status-info-item">
                    <label>Platform Version</label>
                    <div class="glass">${escapeHtml(status.platform_version || 'unknown')}</div>
                </div>
                <div class="status-info-item">
                    <label>Hub Location (~/.skillwaggle_root)</label>
                    <div class="glass">${escapeHtml(status.registered_root || 'Not registered — run: skillwaggle init <git-url-or-path>')}</div>
                </div>
                <div class="status-info-item">
                    <label>Hub Integrity Check</label>
                    <div class="glass">${status.hub_exists ? 'Hub directory present' : 'Hub directory missing'}</div>
                </div>
                ${syncHtml}
            `;
        } catch (error) {
            info.innerHTML = '<div class="error-state">Failed to load platform status.</div>';
        }
    }

    // Initial Load
    loadSkills();
});
