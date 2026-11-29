/**
 * Nithin AI Chatbot Frontend Controller
 * Standalone frontend UI with streaming simulation and pluggable API support.
 * Follows WCAG 2.2 AA accessibility and native <dialog> top-layer semantics.
 */
(function () {
    'use strict';

    const STORAGE_KEY = 'nithin_portfolio_chat_history_v1';
    const MASCOT_SRC = '/static/images/chatbot-mascot.png';

    document.addEventListener('DOMContentLoaded', () => {
        const dialog = document.getElementById('chatbot-dialog');
        const launcherWrap = document.querySelector('.chatbot-launcher-wrap');
        const launcherBtn = document.getElementById('chatbot-launcher');
        const closeBtn = document.getElementById('chatbot-close-btn');
        const clearBtn = document.getElementById('chatbot-clear-btn');
        const soundBtn = document.getElementById('chatbot-sound-btn');
        const messagesEl = document.getElementById('chatbot-messages');
        const welcomeCard = document.getElementById('chatbot-welcome-card');
        const form = document.getElementById('chatbot-form');
        const input = document.getElementById('chatbot-input');
        const sendBtn = document.getElementById('chatbot-send-btn');

        if (!dialog || !messagesEl || !form || !input || !sendBtn) return;

        let isStreaming = false;
        let soundEnabled = false;
        let history = loadHistory();

        function openChat() {
            if (dialog.open) return;
            dialog.show();
            updateExpandedState(true);
            scrollToBottom();
            requestAnimationFrame(() => input.focus());
        }

        function closeChat() {
            if (!dialog.open) return;
            dialog.close();
            if (launcherBtn) launcherBtn.focus();
        }

        function updateExpandedState(isOpen) {
            if (launcherBtn) launcherBtn.setAttribute('aria-expanded', String(isOpen));
            if (launcherWrap) launcherWrap.classList.toggle('is-hidden', isOpen);
        }

        dialog.addEventListener('close', () => {
            updateExpandedState(false);
        });

        if (launcherBtn) launcherBtn.addEventListener('click', openChat);
        if (closeBtn) closeBtn.addEventListener('click', closeChat);

        // Keyboard shortcuts: '/' opens chatbot, 'Escape' closes it
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && dialog.open) {
                e.preventDefault();
                closeChat();
                return;
            }
            if (e.key === '/' && !dialog.open) {
                const tag = document.activeElement?.tagName;
                if (tag === 'INPUT' || tag === 'TEXTAREA' || document.activeElement?.isContentEditable) {
                    return;
                }
                e.preventDefault();
                openChat();
            }
        });

        if (soundBtn) {
            soundBtn.addEventListener('click', () => {
                soundEnabled = !soundEnabled;
                soundBtn.setAttribute('aria-pressed', String(soundEnabled));
                soundBtn.title = soundEnabled ? 'Mute sound effects' : 'Enable sound effects';
                if (soundEnabled) playPop(580, 0.06);
            });
        }

        if (clearBtn) {
            clearBtn.addEventListener('click', () => {
                if (isStreaming) return;
                history = [];
                saveHistory(history);
                renderAllMessages();
                input.focus();
            });
        }

        // Suggestion chip delegation
        messagesEl.addEventListener('click', (e) => {
            const chip = e.target.closest('.chatbot-suggestion-btn');
            if (chip && !isStreaming) {
                const query = chip.getAttribute('data-prompt') || chip.textContent.trim();
                handleUserSubmit(query);
                return;
            }

            const copyBtn = e.target.closest('.chatbot-copy-btn');
            if (copyBtn) {
                const bubbleText = copyBtn.closest('.chatbot-msg-content')?.querySelector('.chatbot-msg-bubble')?.innerText;
                if (bubbleText && navigator.clipboard) {
                    navigator.clipboard.writeText(bubbleText).then(() => {
                        const prev = copyBtn.textContent;
                        copyBtn.textContent = 'Copied';
                        setTimeout(() => { copyBtn.textContent = prev; }, 1600);
                    }).catch(() => {});
                }
            }
        });

        // Auto-resize textarea & Enter-to-send
        input.addEventListener('input', () => {
            input.style.height = 'auto';
            input.style.height = Math.min(input.scrollHeight, 110) + 'px';
            sendBtn.disabled = isStreaming || input.value.trim().length === 0;
        });

        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                if (!isStreaming && input.value.trim().length > 0) {
                    form.requestSubmit();
                }
            }
        });

        form.addEventListener('submit', (e) => {
            e.preventDefault();
            const text = input.value.trim();
            if (!text || isStreaming) return;
            input.value = '';
            input.style.height = 'auto';
            sendBtn.disabled = true;
            handleUserSubmit(text);
        });

        async function handleUserSubmit(text) {
            if (isStreaming) return;
            isStreaming = true;
            sendBtn.disabled = true;

            if (welcomeCard) welcomeCard.hidden = true;

            const userMsg = { role: 'user', text, time: formatTime(new Date()) };
            history.push(userMsg);
            saveHistory(history);
            appendMessageElement(userMsg);
            if (soundEnabled) playPop(520, 0.05);

            const typingEl = appendTypingIndicator();
            scrollToBottom();

            let accumulated = '';
            let bubbleEl = null;

            try {
                const endpoint = window.CHATBOT_API_ENDPOINT || '/api/chat';
                const res = await fetch(endpoint, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: text })
                });

                if (!res.ok) {
                    const errData = await res.json().catch(() => ({}));
                    throw new Error(errData.detail || errData.error || `Request failed (${res.status})`);
                }

                const reader = res.body?.getReader();
                if (!reader) {
                    throw new Error('Streaming is not supported in this browser.');
                }

                const decoder = new TextDecoder();
                let buffer = '';

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;

                    buffer += decoder.decode(value, { stream: true });
                    const lines = buffer.split('\n');
                    buffer = lines.pop() || '';

                    for (const rawLine of lines) {
                        const line = rawLine.trim();
                        if (!line.startsWith('data:')) continue;

                        const jsonStr = line.slice(5).trim();
                        if (!jsonStr) continue;

                        const payload = JSON.parse(jsonStr);
                        if (payload.error) {
                            throw new Error(payload.error);
                        }
                        if (payload.chunk) {
                            if (!bubbleEl) {
                                typingEl.remove();
                                const botMsg = { role: 'bot', text: '', time: formatTime(new Date()) };
                                bubbleEl = appendMessageElement(botMsg);
                            }
                            accumulated += payload.chunk;
                            bubbleEl.innerHTML = renderMarkdown(accumulated);
                            scrollToBottom();
                        }
                    }
                }

                if (!bubbleEl) {
                    typingEl.remove();
                    accumulated = 'I received your message, but no response was generated. Please try again.';
                    const botMsg = { role: 'bot', text: accumulated, time: formatTime(new Date()) };
                    appendMessageElement(botMsg);
                }

                history.push({ role: 'bot', text: accumulated, time: formatTime(new Date()) });
                saveHistory(history);
                if (soundEnabled) playPop(660, 0.06);
            } catch (err) {
                typingEl.remove();
                const errorText = err?.message || 'Unable to connect to the assistant right now. Please try again.';
                if (bubbleEl) {
                    bubbleEl.innerHTML = renderMarkdown(accumulated ? `${accumulated}\n\n*${errorText}*` : errorText);
                } else {
                    const botMsg = { role: 'bot', text: errorText, time: formatTime(new Date()) };
                    appendMessageElement(botMsg);
                }
            } finally {
                isStreaming = false;
                sendBtn.disabled = input.value.trim().length === 0;
            }
        }

        function renderAllMessages() {
            const existingMsgs = messagesEl.querySelectorAll('.chatbot-msg, .chatbot-typing-row');
            existingMsgs.forEach((node) => node.remove());

            if (history.length === 0) {
                if (welcomeCard) welcomeCard.hidden = false;
                return;
            }

            if (welcomeCard) welcomeCard.hidden = true;
            for (const msg of history) {
                appendMessageElement(msg);
            }
            scrollToBottom();
        }

        function appendMessageElement(msg) {
            const row = document.createElement('div');
            row.className = `chatbot-msg chatbot-msg--${msg.role}`;

            if (msg.role === 'bot') {
                const avatar = document.createElement('img');
                avatar.src = MASCOT_SRC;
                avatar.alt = 'Nithin AI';
                avatar.className = 'chatbot-msg-avatar';
                row.appendChild(avatar);
            }

            const content = document.createElement('div');
            content.className = 'chatbot-msg-content';

            const bubble = document.createElement('div');
            bubble.className = 'chatbot-msg-bubble';
            bubble.innerHTML = msg.role === 'bot' ? renderMarkdown(msg.text) : escapeHtml(msg.text);
            content.appendChild(bubble);

            const meta = document.createElement('div');
            meta.className = 'chatbot-msg-meta';
            const timeSpan = document.createElement('span');
            timeSpan.textContent = msg.time || '';
            meta.appendChild(timeSpan);

            if (msg.role === 'bot') {
                const copyBtn = document.createElement('button');
                copyBtn.type = 'button';
                copyBtn.className = 'chatbot-copy-btn';
                copyBtn.textContent = 'Copy';
                copyBtn.setAttribute('aria-label', 'Copy assistant response');
                meta.appendChild(copyBtn);
            }

            content.appendChild(meta);
            row.appendChild(content);
            messagesEl.appendChild(row);
            scrollToBottom();
            return bubble;
        }

        function appendTypingIndicator() {
            const row = document.createElement('div');
            row.className = 'chatbot-msg chatbot-msg--bot chatbot-typing-row';
            row.setAttribute('aria-label', 'Assistant is typing');

            const avatar = document.createElement('img');
            avatar.src = MASCOT_SRC;
            avatar.alt = 'Nithin AI';
            avatar.className = 'chatbot-msg-avatar';

            const typing = document.createElement('div');
            typing.className = 'chatbot-typing';
            typing.innerHTML =
                '<span class="chatbot-typing-dot"></span>' +
                '<span class="chatbot-typing-dot"></span>' +
                '<span class="chatbot-typing-dot"></span>';

            row.appendChild(avatar);
            row.appendChild(typing);
            messagesEl.appendChild(row);
            return row;
        }

        function scrollToBottom() {
            messagesEl.scrollTop = messagesEl.scrollHeight;
        }

        renderAllMessages();
    });

    function escapeHtml(str) {
        return str
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function renderMarkdown(raw) {
        if (!raw) return '';
        let html = escapeHtml(raw);

        // Inline code
        html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
        // Bold
        html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
        // Italic
        html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');
        // Markdown links (safe internal or https)
        html = html.replace(/\[([^\]]+)\]\(((?:https?:\/\/|\/)[^)]+)\)/g, (_, label, url) => {
            const isExternal = url.startsWith('http');
            const extra = isExternal ? ' target="_blank" rel="noopener noreferrer"' : '';
            return `<a href="${url}"${extra}>${label}</a>`;
        });

        const lines = html.split('\n');
        let out = '';
        let inList = false;

        for (const line of lines) {
            const trimmed = line.trim();
            if (trimmed.startsWith('- ')) {
                if (!inList) {
                    out += '<ul>';
                    inList = true;
                }
                out += `<li>${trimmed.slice(2)}</li>`;
            } else {
                if (inList) {
                    out += '</ul>';
                    inList = false;
                }
                if (trimmed.length > 0) {
                    out += `<p>${trimmed}</p>`;
                }
            }
        }
        if (inList) out += '</ul>';
        return out;
    }

    function formatTime(date) {
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    function playPop(freq, duration) {
        try {
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            if (!AudioCtx) return;
            const ctx = new AudioCtx();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(freq, ctx.currentTime);
            gain.gain.setValueAtTime(0.04, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start();
            osc.stop(ctx.currentTime + duration);
        } catch (_) {
            // Audio context blocked or unsupported
        }
    }

    function loadHistory() {
        try {
            const raw = localStorage.getItem(STORAGE_KEY);
            const parsed = raw ? JSON.parse(raw) : [];
            return Array.isArray(parsed) ? parsed.slice(-30) : [];
        } catch (_) {
            return [];
        }
    }

    function saveHistory(items) {
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(items.slice(-30)));
        } catch (_) {
            // Ignore storage quota errors
        }
    }
})();
