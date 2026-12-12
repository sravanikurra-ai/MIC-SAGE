(() => {
    const form = document.getElementById("chat-form");
    const input = document.getElementById("chat-input");
    const messages = document.getElementById("chat-messages");
    const menuToggle = document.querySelector(".menu-toggle");
    const navLinks = document.getElementById("site-menu");
    const feedbackSection = document.getElementById("feedback");

    if (menuToggle && navLinks) {
        menuToggle.addEventListener("click", () => {
            const isOpen = menuToggle.getAttribute("aria-expanded") === "true";
            menuToggle.setAttribute("aria-expanded", String(!isOpen));
            navLinks.classList.toggle("is-open", !isOpen);
        });
        navLinks.addEventListener("click", (event) => {
            if (event.target.closest("a")) {
                menuToggle.setAttribute("aria-expanded", "false");
                navLinks.classList.remove("is-open");
            }
        });
    }

    if (feedbackSection && feedbackSection.querySelector(".feedback-message--error")) {
        feedbackSection.scrollIntoView({ block: "center" });
    }

    if (!form || !input || !messages) return;

    const csrfInput = form.querySelector("[name=csrfmiddlewaretoken]");
    const sendButton = form.querySelector("button[type=submit]");

    function appendMessage(text, sender, links = [], isError = false) {
        const message = document.createElement("div");
        message.className = `message ${sender === "user" ? "message-user" : "message-bot"}${isError ? " message-error" : ""}`;

        const avatar = document.createElement("span");
        avatar.className = "message-avatar";
        avatar.textContent = sender === "user" ? "You" : "M";
        avatar.setAttribute("aria-hidden", "true");

        const content = document.createElement("div");
        content.className = "message-content";
        const paragraph = document.createElement("p");
        paragraph.textContent = text;
        content.appendChild(paragraph);

        if (links.length) {
            const linkList = document.createElement("div");
            linkList.className = "message-links";
            links.forEach((item) => {
                if (!item.url || !/^(https:\/\/|mailto:|tel:)/i.test(item.url)) return;
                const link = document.createElement("a");
                link.href = item.url;
                link.textContent = item.label;
                if (item.url.startsWith("https://")) {
                    link.target = "_blank";
                    link.rel = "noopener noreferrer";
                }
                linkList.appendChild(link);
            });
            if (linkList.childElementCount) content.appendChild(linkList);
        }

        const time = document.createElement("time");
        time.textContent = sender === "user" ? "You" : isError ? "Couldn't send" : "MIC assistant";
        content.appendChild(time);
        message.append(avatar, content);
        messages.appendChild(message);
        messages.scrollTop = messages.scrollHeight;
    }

    async function sendMessage(text) {
        const question = text.trim();
        if (!question || sendButton.disabled) return;
        appendMessage(question, "user");
        input.value = "";
        sendButton.disabled = true;

        try {
            const response = await fetch(form.dataset.endpoint, {
                method: "POST",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                    "X-CSRFToken": csrfInput.value,
                },
                body: new URLSearchParams({ message: question }),
                credentials: "same-origin",
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "The assistant couldn't process your question.");
            appendMessage(data.reply, "bot", data.links);
        } catch (error) {
            appendMessage(error.message || "Something went wrong. Please try again.", "bot", [], true);
        } finally {
            sendButton.disabled = false;
            input.focus();
        }
    }

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        sendMessage(input.value);
    });

    document.querySelectorAll("[data-prompt]").forEach((button) => {
        button.addEventListener("click", () => sendMessage(button.dataset.prompt));
    });
})();
