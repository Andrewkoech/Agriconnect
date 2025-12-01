const ctx = document.getElementById('topCropsChart');
if (ctx) {
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['Maize', 'Beans', 'Wheat', 'Tomatoes'],
      datasets: [{
        label: 'Top Performing Crops',
        data: [12, 9, 5, 3],
        borderWidth: 1
      }]
    },
    options: {
      responsive: true,
      scales: {
        y: { beginAtZero: true }
      }
    }
  });
}
