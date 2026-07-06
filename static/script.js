const chatContainer = document.getElementById("chat-container");
const chatBody = document.getElementById("chat-body");
const userInput = document.getElementById("user-input");
const chatForm = document.getElementById("chat-form");
const appointmentForm = document.getElementById("appointment-form");
const patientForm = document.getElementById("patient-form");
const pdfForm = document.getElementById("pdf-form");
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const authStatus = document.getElementById("auth-status");
const loginLink = document.getElementById("login-link");
const logoutButton = document.getElementById("logout-button");
const accountBanner = document.getElementById("account-banner");
const patientBasicFields = document.querySelectorAll(".patient-basic-field");

let currentPatient = null;

function toggleChat() {
    chatContainer.classList.toggle("open");

    if (chatContainer.classList.contains("open")) {
        userInput.focus();
    }
}

function openChatWithMessage(message) {
    chatContainer.classList.add("open");
    userInput.focus();

    if (message) {
        sendMessage(message);
    }
}

function appendMessage(sender, message) {
    const bubble = document.createElement("div");
    bubble.className = `message ${sender}`;
    bubble.textContent = message;
    chatBody.appendChild(bubble);
    chatBody.scrollTop = chatBody.scrollHeight;
}

function setStatus(id, message, isError = false) {
    const element = document.getElementById(id);
    element.textContent = message;
    element.classList.toggle("error", isError);
}

async function sendMessage(presetMessage) {
    const message = presetMessage || userInput.value.trim();

    if (!message) {
        return;
    }

    appendMessage("user", message);
    userInput.value = "";
    appendMessage("bot loading", "Thinking...");

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({ message }),
        });
        const data = await response.json();

        chatBody.querySelector(".loading")?.remove();
        appendMessage("bot", data.reply || "I could not find a response.");
    } catch (error) {
        chatBody.querySelector(".loading")?.remove();
        appendMessage("bot", "Server error. Please try again.");
    }
}

function sendPreset(message) {
    sendMessage(message);
}

function formToJson(form) {
    return Object.fromEntries(new FormData(form).entries());
}

async function postJson(url, payload) {
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
    });

    return response.json();
}

function updateAuthUi(patient) {
    currentPatient = patient || null;

    if (loginLink) {
        loginLink.classList.toggle("hidden", Boolean(currentPatient));
    }

    if (logoutButton) {
        logoutButton.classList.toggle("hidden", !currentPatient);
    }

    if (accountBanner) {
        accountBanner.classList.toggle("hidden", !currentPatient);
        accountBanner.textContent = currentPatient
            ? `Logged in as ${currentPatient.name}. Appointment will use ${currentPatient.phone}.`
            : "";
    }

    patientBasicFields.forEach((field) => {
        field.classList.toggle("hidden", Boolean(currentPatient));
        field.querySelectorAll("input").forEach((input) => {
            input.required = !currentPatient;
            if (currentPatient) {
                input.value = "";
            }
        });
    });
}

async function loadCurrentUser() {
    try {
        const response = await fetch("/auth/me");
        const data = await response.json();
        updateAuthUi(data.authenticated ? data.patient : null);
    } catch (error) {
        updateAuthUi(null);
    }
}

async function loadDoctors() {
    const doctorList = document.getElementById("doctor-list");

    try {
        const response = await fetch("/appointments/doctors");
        const data = await response.json();
        doctorList.innerHTML = "";

        data.doctors.forEach((doctor) => {
            const card = document.createElement("article");
            card.className = "doctor-card";
            card.innerHTML = `
                <span>${doctor.department}</span>
                <h3>${doctor.name}</h3>
                <p>${doctor.available_days}</p>
                <strong>${doctor.opd_time}</strong>
            `;
            doctorList.appendChild(card);
        });
    } catch (error) {
        doctorList.textContent = "Doctor schedule is unavailable.";
    }
}

chatForm?.addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage();
});

appointmentForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    setStatus("appointment-status", "Submitting...");

    const data = await postJson("/appointments", formToJson(appointmentForm));
    setStatus("appointment-status", data.message, !data.success);

    if (data.success) {
        appointmentForm.reset();
    }
});

patientForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    setStatus("patient-status", "Registering...");

    const data = await postJson("/patients", formToJson(patientForm));
    setStatus("patient-status", data.message, !data.success);

    if (data.success) {
        patientForm.reset();
    }
});

pdfForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    setStatus("pdf-status", "Uploading...");

    const response = await fetch("/upload-pdf", {
        method: "POST",
        body: new FormData(pdfForm),
    });
    const data = await response.json();
    setStatus("pdf-status", data.message, !data.success);

    if (data.success) {
        pdfForm.reset();
    }
});

logoutButton?.addEventListener("click", async () => {
    const data = await postJson("/auth/logout", {});
    updateAuthUi(null);
    appendMessage("bot", data.message);
});

document.querySelectorAll("[data-auth-tab]").forEach((button) => {
    button.addEventListener("click", () => {
        const tab = button.dataset.authTab;
        document.querySelectorAll("[data-auth-tab]").forEach((tabButton) => {
            tabButton.classList.toggle("active", tabButton === button);
        });
        loginForm?.classList.toggle("hidden", tab !== "login");
        registerForm?.classList.toggle("hidden", tab !== "register");
        if (authStatus) {
            authStatus.textContent = "";
            authStatus.classList.remove("error");
        }
    });
});

loginForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    setStatus("auth-status", "Logging in...");

    const data = await postJson("/auth/login", formToJson(loginForm));
    setStatus("auth-status", data.message, !data.success);

    if (data.success) {
        window.location.href = "/#appointment";
    }
});

registerForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    setStatus("auth-status", "Creating account...");

    const data = await postJson("/auth/register", formToJson(registerForm));
    setStatus("auth-status", data.message, !data.success);

    if (data.success) {
        window.location.href = "/#appointment";
    }
});

if (chatBody) {
    appendMessage("bot", "Hello, welcome to Smart Hospital. How can I help you today?");
}

loadCurrentUser();

if (document.getElementById("doctor-list")) {
    loadDoctors();
}
