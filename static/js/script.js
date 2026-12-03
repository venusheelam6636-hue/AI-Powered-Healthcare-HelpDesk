// ==========================
// Auto Scroll to Latest Message
// ==========================

window.onload = function () {

    const chatBody = document.getElementById("chatBody");

    if (chatBody) {

        chatBody.scrollTop = chatBody.scrollHeight;

    }

};

// ==========================
// Press Enter to Send
// ==========================

const form = document.getElementById("chatForm");
const input = document.getElementById("question");

if (form && input) {

    input.addEventListener("keydown", function (e) {

        if (e.key === "Enter" && !e.shiftKey) {

            e.preventDefault();

            form.submit();

        }

    });

}

// ==========================
// AI Thinking Animation
// ==========================

if (form) {

    form.addEventListener("submit", function () {

        const chatBody = document.getElementById("chatBody");

        const loading = document.createElement("div");

        loading.className = "message bot";

        loading.innerHTML = `
            <div class="bubble bot-bubble">
                <strong>🤖 AI Health Assistant</strong><br><br>
                <div class="typing">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
                Thinking...
            </div>
        `;

        chatBody.appendChild(loading);

        chatBody.scrollTop = chatBody.scrollHeight;

    });

}