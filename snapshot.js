'use strict';

// The generated report carries inert, validated JSON. No CSV or network access here.
const {views: results, cohort: acquisition, checks, runs} =
  JSON.parse(document.getElementById('report-data').textContent);
