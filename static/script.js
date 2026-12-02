async function loadIncidents() {

    const container = document.getElementById("incidents");

    container.innerHTML = "Loading incidents...";

    try {

        const response = await fetch("/api/incidents");

        const incidents = await response.json();

        container.innerHTML = "";

        incidents.forEach(incident => {

            const card = document.createElement("div");

            card.className = "incident-card";

            card.innerHTML = `
                <h3>
                    Incident #${incident.incident_id}
                </h3>

                <p>
                    <strong>Type:</strong>
                    ${incident.incident_type}
                </p>

                <p>
                    <strong>Location:</strong>
                    ${incident.location}
                </p>

                <p>
                    <strong>People affected:</strong>
                    ${incident.people_affected}
                </p>

                <p>
                    <strong>Severity:</strong>
                    ${incident.severity}
                </p>

                <p>
                    <strong>Status:</strong>
                    <span class="status ${incident.status.toLowerCase()}">
                        ${incident.status}
                    </span>
                </p>

                ${
                    incident.status === "Pending"
                    ?
                    `<button
                        class="match-button"
                        onclick="findMatch(${incident.incident_id})">
                        🤖 Find AI Resource
                    </button>`
                    :
                    `<p>✅ Resource already assigned</p>`
                }

                <div id="recommendation-${incident.incident_id}">
                </div>
            `;

            container.appendChild(card);

        });

    } catch (error) {

        container.innerHTML =
            "<p>❌ Failed to load incidents.</p>";

        console.error(error);
    }
}


async function findMatch(incidentId) {

    const recommendation =
        document.getElementById(
            `recommendation-${incidentId}`
        );

    recommendation.innerHTML =
        "🤖 AI is finding the best resource...";

    try {

        const response = await fetch(
            `/api/match/${incidentId}`
        );

        const data = await response.json();

        if (!data.recommendation) {

            recommendation.innerHTML = `
                <div class="recommendation">
                    ❌ No suitable resource available
                </div>
            `;

            return;
        }

        const resource = data.recommendation;

        recommendation.innerHTML = `
            <div class="recommendation">

                <h3>⭐ AI Recommendation</h3>

                <p>
                    <strong>Resource:</strong>
                    ${resource.resource_name}
                </p>

                <p>
                    <strong>Type:</strong>
                    ${resource.resource_type}
                </p>

                <p>
                    <strong>Capacity:</strong>
                    ${resource.capacity}
                </p>

                <p>
                    <strong>Distance:</strong>
                    ${resource.distance_km} km
                </p>

                <p>
                    <strong>Matching Score:</strong>
                    ${resource.matching_score} / 100
                </p>

                <p>
                    <strong>AI Prediction:</strong>
                    ${resource.ai_prediction}
                </p>

                <p>
                    <strong>AI Confidence:</strong>
                    ${resource.ai_confidence}%
                </p>

                <p>
                    <strong>Final Score:</strong>
                    ${resource.final_score} / 100
                </p>

                <button
                    class="allocate-button"
                    onclick="allocateResource(
                        ${incidentId},
                        ${resource.resource_id}
                    )">
                    ✅ Approve & Allocate
                </button>

            </div>
        `;

    } catch (error) {

        recommendation.innerHTML =
            "<p>❌ AI matching failed.</p>";

        console.error(error);
    }
}


async function allocateResource(
    incidentId,
    resourceId
) {

    const officerId = 2;

    try {

        const response = await fetch(
            "/api/allocate",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body: JSON.stringify({

                    incident_id: incidentId,

                    resource_id: resourceId,

                    officer_id: officerId
                })
            }
        );

        const data = await response.json();

        if (data.status === "success") {

            alert(
                "✅ Resource allocated successfully!"
            );

            loadIncidents();

        } else {

            alert(
                "❌ Allocation failed: " +
                data.message
            );
        }

    } catch (error) {

        alert(
            "❌ Server error during allocation."
        );

        console.error(error);
    }
}


loadIncidents();