const form = document.getElementById("chatForm");
const chatBody = document.getElementById("chatBody");
const newChatBtn = document.getElementById("newChatBtn");
const input = document.getElementById("question");
const conversationList = document.getElementById("conversationList");

// Current active conversation
let currentConversationId = null;


// ==========================================
// ESCAPE HTML
// ==========================================

function escapeHTML(text) {

    const div = document.createElement("div");

    div.textContent = text;

    return div.innerHTML;
}


// ==========================================
// FORMAT MARKDOWN FOR OLD AI MESSAGES
// ==========================================

function formatMarkdown(text) {

    let formatted = escapeHTML(text);

    // Bold
    formatted = formatted.replace(
        /\*\*(.*?)\*\*/g,
        "<strong>$1</strong>"
    );

    // Headings
    formatted = formatted.replace(
        /^### (.*)$/gm,
        "<h3>$1</h3>"
    );

    formatted = formatted.replace(
        /^## (.*)$/gm,
        "<h2>$1</h2>"
    );

    formatted = formatted.replace(
        /^# (.*)$/gm,
        "<h1>$1</h1>"
    );

    // Bullet points
    formatted = formatted.replace(
        /^[-•] (.*)$/gm,
        "<li>$1</li>"
    );

    // Line breaks
    formatted = formatted.replace(
        /\n/g,
        "<br>"
    );

    return formatted;
}


// ==========================================
// SHOW WELCOME SCREEN
// ==========================================

function showWelcomeScreen() {

    chatBody.innerHTML = `

        <div class="welcome-chat">

            <i class="fa-solid fa-heart-pulse"></i>

            <h2>New Chat 👋</h2>

            <p>
                Ask me any healthcare question.
            </p>

            <div class="example">

                <strong>Examples</strong>

                <div class="example-questions">

                    <button
                        type="button"
                        class="example-question"
                    >
                        I have a headache
                    </button>

                    <button
                        type="button"
                        class="example-question"
                    >
                        What is diabetes?
                    </button>

                    <button
                        type="button"
                        class="example-question"
                    >
                        How can I reduce fever?
                    </button>

                    <button
                        type="button"
                        class="example-question"
                    >
                        Healthy diet tips
                    </button>

                </div>

            </div>

        </div>

    `;
}


// ==========================================
// LOAD RECENT CONVERSATIONS
// ==========================================

async function loadConversations() {

    try {

        const response = await fetch("/get_conversations");

        const data = await response.json();


        if (!response.ok || data.error) {

            console.error(
                data.error ||
                "Could not load conversations"
            );

            return;
        }


        // Clear sidebar
        conversationList.innerHTML = "";


        // No conversations
        if (
            !data.conversations ||
            data.conversations.length === 0
        ) {

            conversationList.innerHTML = `

                <div class="empty-history">

                    <i class="fa-solid fa-comments"></i>

                    <p>
                        Your conversations will appear here.
                    </p>

                </div>

            `;

            return;
        }


        // ==========================================
        // ADD CONVERSATIONS
        // ==========================================

        data.conversations.forEach(function (conversation) {

            // Main wrapper
            const wrapper =
                document.createElement("div");

            wrapper.className =
                "conversation-row";


            // ==========================================
            // CHAT BUTTON
            // ==========================================

            const item =
                document.createElement("button");

            item.type = "button";

            item.className =
                "conversation-item";


            // Active conversation
            if (
                Number(currentConversationId) ===
                Number(conversation.id)
            ) {

                item.classList.add("active");

            }


            item.innerHTML = `

                <i class="fa-solid fa-message"></i>

                <span>
                    ${escapeHTML(conversation.title)}
                </span>

            `;


            // Open conversation
            item.addEventListener(
                "click",
                function () {

                    openConversation(
                        conversation.id
                    );

                }
            );


            // ==========================================
            // DELETE BUTTON
            // ==========================================

            const deleteBtn =
                document.createElement("button");

            deleteBtn.type = "button";

            deleteBtn.className =
                "delete-chat-btn";

            deleteBtn.title =
                "Delete chat";

            deleteBtn.setAttribute(
                "aria-label",
                "Delete chat"
            );


            deleteBtn.innerHTML = `

                <i class="fa-solid fa-trash"></i>

            `;


            // Delete conversation
            deleteBtn.addEventListener(
                "click",
                function (event) {

                    // Prevent opening the chat
                    event.stopPropagation();

                    deleteConversation(
                        conversation.id,
                        conversation.title
                    );

                }
            );


            // Add elements
            wrapper.appendChild(item);

            wrapper.appendChild(deleteBtn);

            conversationList.appendChild(wrapper);

        });


    } catch (error) {

        console.error(
            "Error loading conversations:",
            error
        );

    }

}


// ==========================================
// DELETE CONVERSATION
// ==========================================

async function deleteConversation(
    conversationId,
    conversationTitle
) {

    const confirmed = confirm(

        `Delete this chat?\n\n"${conversationTitle}"\n\nThis action cannot be undone.`

    );


    if (!confirmed) {

        return;

    }


    try {

        const response = await fetch(

            `/delete_conversation/${conversationId}`,

            {
                method: "DELETE"
            }

        );


        const data = await response.json();


        if (!response.ok || data.error) {

            alert(

                data.error ||
                "Unable to delete this chat."

            );

            return;

        }


        // ==========================================
        // IF DELETED CHAT IS CURRENTLY OPEN
        // ==========================================

        if (

            Number(currentConversationId) ===
            Number(conversationId)

        ) {

            currentConversationId = null;

            showWelcomeScreen();

        }


        // ==========================================
        // REFRESH RECENT CHATS
        // ==========================================

        await loadConversations();


        // Focus input
        input.focus();


    } catch (error) {

        console.error(
            "Error deleting conversation:",
            error
        );


        alert(
            "Something went wrong while deleting the chat."
        );

    }

}


// ==========================================
// OPEN OLD CONVERSATION
// ==========================================

async function openConversation(conversationId) {

    try {

        const response = await fetch(

            `/get_conversation/${conversationId}`

        );


        const data = await response.json();


        if (!response.ok || data.error) {

            alert(

                data.error ||
                "Unable to load conversation."

            );

            return;

        }


        // Set active conversation
        currentConversationId =

            data.conversation_id ||
            conversationId;


        // Clear current chat
        chatBody.innerHTML = "";


        // ==========================================
        // SHOW SAVED MESSAGES
        // ==========================================

        data.messages.forEach(function (message) {

            // USER MESSAGE
            if (message.role === "user") {

                chatBody.insertAdjacentHTML(

                    "beforeend",

                    `

                    <div class="message user">

                        <div class="bubble user-bubble">

                            <strong>
                                👤 You
                            </strong>

                            <hr>

                            ${escapeHTML(
                                message.content
                            )}

                        </div>

                    </div>

                    `

                );

            }


            // AI MESSAGE
            else {

                chatBody.insertAdjacentHTML(

                    "beforeend",

                    `

                    <div class="message bot">

                        <div class="bubble bot-bubble">

                            <strong>
                                🤖 AI Health Assistant
                            </strong>

                            <hr>

                            <div class="ai-response">

                                ${formatMarkdown(
                                    message.content
                                )}

                            </div>

                        </div>

                    </div>

                    `

                );

            }

        });


        // Scroll down
        chatBody.scrollTop =
            chatBody.scrollHeight;


        // Refresh active state
        loadConversations();


        // Focus input
        input.focus();


    } catch (error) {

        console.error(
            "Error opening conversation:",
            error
        );

    }

}


// ==========================================
// SEND MESSAGE
// ==========================================

form.addEventListener(

    "submit",

    async function (event) {

        event.preventDefault();


        const question =
            input.value.trim();


        if (!question) {

            return;

        }


        // ==========================================
        // REMOVE WELCOME SCREEN
        // ==========================================

        const welcomeChat =
            document.querySelector(
                ".welcome-chat"
            );


        if (welcomeChat) {

            welcomeChat.remove();

        }


        // ==========================================
        // SHOW USER MESSAGE
        // ==========================================

        chatBody.insertAdjacentHTML(

            "beforeend",

            `

            <div class="message user">

                <div class="bubble user-bubble">

                    <strong>
                        👤 You
                    </strong>

                    <hr>

                    ${escapeHTML(question)}

                </div>

            </div>

            `

        );


        // ==========================================
        // SHOW THINKING MESSAGE
        // ==========================================

        chatBody.insertAdjacentHTML(

            "beforeend",

            `

            <div class="message bot" id="loading">

                <div class="bubble bot-bubble">

                    🤖 Thinking...

                </div>

            </div>

            `

        );


        chatBody.scrollTop =
            chatBody.scrollHeight;


        // Clear input
        input.value = "";


        // Disable input while AI responds
        input.disabled = true;


        try {

            // ==========================================
            // SEND TO FLASK
            // ==========================================

            const response = await fetch(

                "/ask_ai",

                {

                    method: "POST",

                    headers: {

                        "Content-Type":
                            "application/x-www-form-urlencoded"

                    },

                    body:
                        new URLSearchParams({

                            question: question,

                            conversation_id:
                                currentConversationId || ""

                        })

                }

            );


            const data =
                await response.json();


            // Remove loading message
            const loading =
                document.getElementById(
                    "loading"
                );


            if (loading) {

                loading.remove();

            }


            // ==========================================
            // HANDLE ERROR
            // ==========================================

            if (

                !response.ok ||
                data.error

            ) {

                chatBody.insertAdjacentHTML(

                    "beforeend",

                    `

                    <div class="message bot">

                        <div class="bubble bot-bubble">

                            <strong>
                                ⚠️ Error
                            </strong>

                            <hr>

                            ${escapeHTML(

                                data.error ||
                                "Something went wrong. Please try again."

                            )}

                        </div>

                    </div>

                    `

                );

            }


            // ==========================================
            // HANDLE AI RESPONSE
            // ==========================================

            else {

                // Save current conversation
                currentConversationId =
                    data.conversation_id;


                // Show AI response
                chatBody.insertAdjacentHTML(

                    "beforeend",

                    `

                    <div class="message bot">

                        <div class="bubble bot-bubble">

                            <strong>
                                🤖 AI Health Assistant
                            </strong>

                            <hr>

                            <div class="ai-response">

                                ${data.answer}

                            </div>

                        </div>

                    </div>

                    `

                );


                // Refresh Recent Chats
                loadConversations();

            }


            // Scroll down
            chatBody.scrollTop =
                chatBody.scrollHeight;


        } catch (error) {

            // Remove loading
            const loading =
                document.getElementById(
                    "loading"
                );


            if (loading) {

                loading.remove();

            }


            // Show connection error
            chatBody.insertAdjacentHTML(

                "beforeend",

                `

                <div class="message bot">

                    <div class="bubble bot-bubble">

                        <strong>
                            ⚠️ Connection Error
                        </strong>

                        <hr>

                        Something went wrong.
                        Please try again.

                    </div>

                </div>

                `

            );


            chatBody.scrollTop =
                chatBody.scrollHeight;


        } finally {

            // Enable input
            input.disabled = false;

            input.focus();

        }

    }

);


// ==========================================
// NEW CHAT BUTTON
// ==========================================

newChatBtn.addEventListener(

    "click",

    function () {

        // Reset conversation
        currentConversationId = null;


        // Show welcome screen
        showWelcomeScreen();


        // Refresh Recent Chats
        loadConversations();


        // Focus input
        input.focus();

    }

);


// ==========================================
// CLICKABLE EXAMPLE QUESTIONS
// ==========================================

document.addEventListener(

    "click",

    function (event) {

        const exampleQuestion =
            event.target.closest(
                ".example-question"
            );


        if (!exampleQuestion) {

            return;

        }


        // Put example into input
        input.value =
            exampleQuestion
                .textContent
                .trim();


        // Automatically send
        form.requestSubmit();

    }

);


// ==========================================
// LOAD RECENT CHATS ON PAGE OPEN
// ==========================================

loadConversations();