// Handle search submission
document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("search-form");
    const input = document.getElementById("search-input");
  
    if (form) {
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        const query = input.value.trim();
        if (query) {
          // Redirect to results page with query param
          window.location.href = `results.html?q=${encodeURIComponent(query)}`;
        }
      });
    }
  
    // If on results page, fetch and display results
    if (window.location.pathname.endsWith("results.html")) {
      const params = new URLSearchParams(window.location.search);
      const query = params.get("q");
  
      if (query) {
        input.value = query; // keep query in box
        fetchResults(query);
      }
    }
  });
  
  // Fetch results from Flask API
  async function fetchResults(query) {
    try {
      const response = await fetch("https://seagull-search-engine.onrender.com/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: query, limit: 10 })
      });
  
      const data = await response.json();
      displayResults(data);
    } catch (error) {
      console.error("Error fetching results:", error);
    }
  }
  
  // Display results on page
  function displayResults(results) {
    const resultsList = document.getElementById("results-list");
    resultsList.innerHTML = "";
  
    results.forEach(item => {
      const div = document.createElement("div");
      div.classList.add("result-item");
  
      div.innerHTML = `
        <a href="${item.url}" class="result-title">${item.title}</a>
        <div class="result-url">${item.url}</div>
        <div class="result-score">Score: ${item.score}</div>
      `;
  
      resultsList.appendChild(div);
    });
  }

  function displayResults(results) {
    const resultsList = document.getElementById("results-list");
    resultsList.innerHTML = "";
  
    results.forEach(result => {
      const item = document.createElement("div");
      item.classList.add("result-item");
      item.innerHTML = `
        <h3><a href="${result.url}" target="_blank">${result.title}</a></h3>
        <div class="url">${result.url}</div>
        <div class="snippet">Score: ${result.score}</div>
      `;
      resultsList.appendChild(item);
    });
  }
  