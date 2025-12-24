function isValidURL(url) {
  try {
    if (!url.includes("://")) url = "http://" + url;
    const parsed = new URL(url);
    const domainRegex = /^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    return domainRegex.test(parsed.hostname);
  } catch (e) {
    return false;
  }
}

document.getElementById("checkBtn").addEventListener("click", () => {
  const urlInput = document.getElementById("urlInput").value.trim();
  const resultDiv = document.getElementById("result");

  if (!urlInput) {
    resultDiv.innerText = "Please enter a URL";
    resultDiv.style.background = "rgba(255,255,255,0.1)";
    resultDiv.style.color = "#99c0ff";
    resultDiv.style.fontSize = "13px";
    return;
  }

  if (!isValidURL(urlInput)) {
    resultDiv.innerText = "Please enter a valid URL";
    resultDiv.style.background = "rgba(255,255,255,0.1)";
    resultDiv.style.color = "#ffcc88";
    resultDiv.style.fontSize = "13px";
    return;
  }

  const dummyFeatures = Array(79).fill(0);
  if (!dummyFeatures || dummyFeatures.length === 0) {
    resultDiv.innerText = "No features to send";
    resultDiv.style.background = "rgba(255,255,255,0.1)";
    resultDiv.style.color = "#99c0ff";
    resultDiv.style.fontSize = "13px";
    return;
  }

  resultDiv.innerText = "Checking...";
  resultDiv.style.background = "rgba(255,255,255,0.1)";
  resultDiv.style.color = "#fff";
  resultDiv.style.fontSize = "14px";

  chrome.runtime.sendMessage(
    { type: "check_url", url: urlInput },
    (response) => {
      if (!response) {
        resultDiv.innerText = "Error: No response from server";
        resultDiv.style.background = "rgba(255,0,80,0.1)";
        resultDiv.style.color = "#ff7f8d";
        resultDiv.style.fontSize = "13px";
        return;
      }

      if (response.ok) {
        const res = response.result;
        const prediction = res.prediction;
        const expandedUrl = res.expanded_url || urlInput;
        const stage = res.stage || "none";

        let output = `Classification: ${prediction}\n\n`;

        // Show Safe Browsing result
        if (stage === "pre-expansion") {
          output += "Google Safe Browsing:\n";
          output += "Original URL: MATCH FOUND\n";
          output += "Expanded URL: Not checked\n";
        } 
        else if (stage === "post-expansion") {
          output += "Google Safe Browsing:\n";
          output += "Original URL: No match\n";
          output += "Expanded URL: MATCH FOUND\n";
        } 
        else {
          output += "Google Safe Browsing:\n";
          output += "Original URL: No match\n";
          output += "Expanded URL: No match\n";
        }

        output += `\nExpanded URL:\n${expandedUrl}`;

        resultDiv.innerText = output;
        resultDiv.style.fontSize = "14px";

        if (prediction.toLowerCase() === "benign") {
          resultDiv.style.background = "rgba(0,255,150,0.2)";
          resultDiv.style.color = "#00ffaa";
        } else {
          resultDiv.style.background = "rgba(255,0,80,0.2)";
          resultDiv.style.color = "#ff4f6d";
        }
      } else {
        resultDiv.innerText = `Error: ${response.error}`;
        resultDiv.style.background = "rgba(255,0,80,0.1)";
        resultDiv.style.color = "#ff7f8d";
        resultDiv.style.fontSize = "13px";
      }
    }
  );

});

const toggleBtn = document.getElementById("toggleTooltipBtn");

chrome.storage.sync.get(["tooltipEnabled"], (data) => {
  let enabled;
  if (data.tooltipEnabled === undefined) {
    enabled = true;
    chrome.storage.sync.set({ tooltipEnabled: enabled });
  } else {
    enabled = data.tooltipEnabled;
  }
  updateToggleButton(enabled);
});

toggleBtn.addEventListener("click", () => {
  chrome.storage.sync.get(["tooltipEnabled"], (data) => {
    const newState = !data.tooltipEnabled;
    chrome.storage.sync.set({ tooltipEnabled: newState }, () => {
      updateToggleButton(newState);
    });
  });
});

function updateToggleButton(state) {
  if (state) {
    toggleBtn.textContent = "Tooltip: ON";
    toggleBtn.classList.add("on");
  } else {
    toggleBtn.textContent = "Tooltip: OFF";
    toggleBtn.classList.remove("on");
  }
}
