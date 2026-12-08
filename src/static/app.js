document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const messageDiv = document.getElementById("message");
  const clubsList = document.getElementById("clubs-list");
  const loginForm = document.getElementById("login-form");
  const logoutButton = document.getElementById("logout-button");
  const clubMessage = document.getElementById("club-message");
  const accountStatus = document.getElementById("account-status");
  const clubManagement = document.getElementById("club-management");
  const createClubForm = document.getElementById("create-club-form");
  const managedClubsList = document.getElementById("managed-clubs-list");
  let authorization = null;
  let currentUser = null;

  // Function to fetch activities from API
  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();

      // Clear loading message
      activitiesList.innerHTML = "";

      // Populate activities list
      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const spotsLeft =
          details.max_participants - details.participants.length;

        // Create participants HTML with delete icons instead of bullet points
        const participantsHTML =
          details.participants.length > 0
            ? `<div class="participants-section">
              <h5>Participants:</h5>
              <ul class="participants-list">
                ${details.participants
                  .map(
                    (email) =>
                      `<li><span class="participant-email">${email}</span><button class="delete-btn" data-activity="${name}" data-email="${email}">❌</button></li>`
                  )
                  .join("")}
              </ul>
            </div>`
            : `<p><em>No participants yet</em></p>`;

        activityCard.innerHTML = `
          <h4>${name}</h4>
          <p>${details.description}</p>
          <p><strong>Schedule:</strong> ${details.schedule}</p>
          <p><strong>Availability:</strong> ${spotsLeft} spots left</p>
          <div class="participants-container">
            ${participantsHTML}
          </div>
        `;

        activitiesList.appendChild(activityCard);

        // Add option to select dropdown
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        activitySelect.appendChild(option);
      });

      // Add event listeners to delete buttons
      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", handleUnregister);
      });
    } catch (error) {
      activitiesList.innerHTML =
        "<p>Failed to load activities. Please try again later.</p>";
      console.error("Error fetching activities:", error);
    }
  }

  // Handle unregister functionality
  async function handleUnregister(event) {
    const button = event.target;
    const activity = button.getAttribute("data-activity");
    const email = button.getAttribute("data-email");

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
        }
      );

      const result = await response.json();

      if (response.ok) {
        messageDiv.textContent = result.message;
        messageDiv.className = "success";

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        messageDiv.textContent = result.detail || "An error occurred";
        messageDiv.className = "error";
      }

      messageDiv.classList.remove("hidden");

      // Hide message after 5 seconds
      setTimeout(() => {
        messageDiv.classList.add("hidden");
      }, 5000);
    } catch (error) {
      messageDiv.textContent = "Failed to unregister. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error unregistering:", error);
    }
  }

  // Handle form submission
  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const activity = document.getElementById("activity").value;

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/signup?email=${encodeURIComponent(email)}`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (response.ok) {
        messageDiv.textContent = result.message;
        messageDiv.className = "success";
        signupForm.reset();

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        messageDiv.textContent = result.detail || "An error occurred";
        messageDiv.className = "error";
      }

      messageDiv.classList.remove("hidden");

      // Hide message after 5 seconds
      setTimeout(() => {
        messageDiv.classList.add("hidden");
      }, 5000);
    } catch (error) {
      messageDiv.textContent = "Failed to sign up. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error signing up:", error);
    }
  });

  function showClubMessage(message, isError = false) {
    clubMessage.textContent = message;
    clubMessage.className = isError ? "error" : "success";
    clubMessage.classList.remove("hidden");
  }

  async function clubRequest(url, options = {}) {
    const headers = new Headers(options.headers || {});
    if (authorization) {
      headers.set("Authorization", authorization);
    }
    if (options.body) {
      headers.set("Content-Type", "application/json");
    }

    const response = await fetch(url, { ...options, headers });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail || "The request could not be completed");
    }
    return result;
  }

  function addClubDetail(card, label, value) {
    const detail = document.createElement("p");
    const heading = document.createElement("strong");
    heading.textContent = `${label}: `;
    detail.append(heading, document.createTextNode(value || "Not specified"));
    card.appendChild(detail);
  }

  async function loadClubs() {
    try {
      const clubs = await clubRequest("/clubs");
      clubsList.replaceChildren();
      if (clubs.length === 0) {
        clubsList.innerHTML = "<p>No clubs have been created yet.</p>";
        return;
      }

      clubs.forEach((club) => {
        const card = document.createElement("article");
        card.className = "activity-card";
        const heading = document.createElement("h4");
        heading.textContent = club.name;
        const description = document.createElement("p");
        description.textContent = club.description;
        card.append(heading, description);
        addClubDetail(card, "Category", club.category);
        addClubDetail(card, "Contact", club.contact);
        addClubDetail(card, "Schedule", club.schedule);
        addClubDetail(card, "Officers", club.officers.join(", "));
        addClubDetail(card, "Club leaders", club.leaders.join(", "));

        if (currentUser?.role === "student") {
          const requestButton = document.createElement("button");
          requestButton.textContent = "Request to Join";
          requestButton.addEventListener("click", async () => {
            try {
              const result = await clubRequest(
                `/clubs/${encodeURIComponent(club.name)}/membership-requests`,
                { method: "POST" }
              );
              showClubMessage(result.message);
              requestButton.disabled = true;
              requestButton.textContent = "Request Sent";
            } catch (error) {
              showClubMessage(error.message, true);
            }
          });
          card.appendChild(requestButton);
        }
        clubsList.appendChild(card);
      });
    } catch (error) {
      clubsList.innerHTML = "<p>Failed to load clubs. Please try again later.</p>";
      console.error("Error fetching clubs:", error);
    }
  }

  function renderManagedClubs(clubs) {
    managedClubsList.replaceChildren();
    Object.entries(clubs).forEach(([name, club]) => {
      const card = document.createElement("article");
      card.className = "activity-card managed-club";
      const heading = document.createElement("h4");
      heading.textContent = name;
      card.appendChild(heading);

      const membersTitle = document.createElement("h5");
      membersTitle.textContent = "Members";
      card.appendChild(membersTitle);
      const members = document.createElement("p");
      members.textContent = club.members.length ? club.members.join(", ") : "No members yet";
      card.appendChild(members);

      const requestsTitle = document.createElement("h5");
      requestsTitle.textContent = "Pending membership requests";
      card.appendChild(requestsTitle);
      if (club.pending_members.length === 0) {
        const noRequests = document.createElement("p");
        noRequests.textContent = "No pending requests";
        card.appendChild(noRequests);
      } else {
        club.pending_members.forEach((email) => {
          const request = document.createElement("div");
          request.className = "membership-request";
          const address = document.createElement("span");
          address.textContent = email;
          request.appendChild(address);
          ["approve", "reject"].forEach((decision) => {
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = decision === "approve" ? "Approve" : "Reject";
            button.addEventListener("click", async () => {
              try {
                const result = await clubRequest(
                  `/clubs/${encodeURIComponent(name)}/membership-requests/${encodeURIComponent(email)}/decision`,
                  {
                    method: "POST",
                    body: JSON.stringify({ decision }),
                  }
                );
                showClubMessage(result.message);
                await loadManagedClubs();
              } catch (error) {
                showClubMessage(error.message, true);
              }
            });
            request.appendChild(button);
          });
          card.appendChild(request);
        });
      }

      const updateForm = document.createElement("form");
      updateForm.dataset.club = name;
      updateForm.className = "club-update-form";
      [
        ["contact", "Contact"],
        ["category", "Category"],
        ["description", "Description"],
        ["schedule", "Schedule"],
      ].forEach(([field, label]) => {
        const group = document.createElement("div");
        group.className = "form-group";
        const inputLabel = document.createElement("label");
        inputLabel.textContent = `${label}:`;
        const input = field === "description"
          ? document.createElement("textarea")
          : document.createElement("input");
        input.name = field;
        input.required = true;
        input.value = club[field];
        group.append(inputLabel, input);
        updateForm.appendChild(group);
      });
      const officersGroup = document.createElement("div");
      officersGroup.className = "form-group";
      const officersLabel = document.createElement("label");
      officersLabel.textContent = "Officers (comma-separated):";
      const officersInput = document.createElement("input");
      officersInput.name = "officers";
      officersInput.value = club.officers.join(", ");
      officersGroup.append(officersLabel, officersInput);
      updateForm.appendChild(officersGroup);
      if (currentUser?.role === "administrator") {
        const leadersGroup = document.createElement("div");
        leadersGroup.className = "form-group";
        const leadersLabel = document.createElement("label");
        leadersLabel.textContent = "Club leader emails (comma-separated):";
        const leadersInput = document.createElement("input");
        leadersInput.name = "leaders";
        leadersInput.value = club.leaders.join(", ");
        leadersInput.required = true;
        leadersGroup.append(leadersLabel, leadersInput);
        updateForm.appendChild(leadersGroup);
      }
      const saveButton = document.createElement("button");
      saveButton.textContent = "Save club details";
      updateForm.appendChild(saveButton);
      card.appendChild(updateForm);
      managedClubsList.appendChild(card);
    });
  }

  async function loadManagedClubs() {
    try {
      renderManagedClubs(await clubRequest("/managed-clubs"));
    } catch (error) {
      showClubMessage(error.message, true);
    }
  }

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;
    const bytes = new TextEncoder().encode(`${email}:${password}`);
    const basicCredentials = Array.from(bytes, (byte) =>
      String.fromCharCode(byte)
    ).join("");
    authorization = `Basic ${btoa(basicCredentials)}`;

    try {
      currentUser = await clubRequest("/auth/me");
      accountStatus.textContent = `Signed in as ${currentUser.email} (${currentUser.role.replace("_", " ")}).`;
      document.getElementById("login-password").value = "";
      loginForm.querySelector('button[type="submit"]').classList.add("hidden");
      logoutButton.classList.remove("hidden");
      clubManagement.classList.toggle("hidden", currentUser.role === "student");
      createClubForm.classList.toggle("hidden", currentUser.role !== "administrator");
      showClubMessage("Signed in successfully.");
      await Promise.all([loadClubs(), loadManagedClubs()]);
    } catch (error) {
      authorization = null;
      currentUser = null;
      showClubMessage(error.message, true);
    }
  });

  logoutButton.addEventListener("click", async () => {
    authorization = null;
    currentUser = null;
    accountStatus.textContent = "Sign in to request club membership or manage clubs.";
    loginForm.querySelector('button[type="submit"]').classList.remove("hidden");
    logoutButton.classList.add("hidden");
    clubManagement.classList.add("hidden");
    createClubForm.classList.add("hidden");
    await loadClubs();
  });

  createClubForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const splitList = (value) => value.split(",").map((item) => item.trim()).filter(Boolean);
    const club = {
      name: document.getElementById("club-name").value.trim(),
      contact: document.getElementById("club-contact").value.trim(),
      category: document.getElementById("club-category").value.trim(),
      description: document.getElementById("club-description").value.trim(),
      schedule: document.getElementById("club-schedule").value.trim(),
      leaders: splitList(document.getElementById("club-leaders").value),
      officers: splitList(document.getElementById("club-officers").value),
    };
    try {
      await clubRequest("/clubs", { method: "POST", body: JSON.stringify(club) });
      showClubMessage(`Created ${club.name}.`);
      createClubForm.reset();
      await Promise.all([loadClubs(), loadManagedClubs()]);
    } catch (error) {
      showClubMessage(error.message, true);
    }
  });

  managedClubsList.addEventListener("submit", async (event) => {
    const form = event.target.closest("form[data-club]");
    if (!form) {
      return;
    }
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(form));
    fields.officers = fields.officers.split(",").map((item) => item.trim()).filter(Boolean);
    if (fields.leaders) {
      fields.leaders = fields.leaders.split(",").map((item) => item.trim()).filter(Boolean);
    }
    try {
      await clubRequest(`/clubs/${encodeURIComponent(form.dataset.club)}`, {
        method: "PUT",
        body: JSON.stringify(fields),
      });
      showClubMessage(`Updated ${form.dataset.club}.`);
      await Promise.all([loadClubs(), loadManagedClubs()]);
    } catch (error) {
      showClubMessage(error.message, true);
    }
  });

  // Initialize app
  fetchActivities();
  loadClubs();
});
