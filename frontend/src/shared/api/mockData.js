// Sample data for the mock. Groundwater figures are copied from
// data/tables/maharashtra_2025_taluka.csv and maharashtra_2024_taluka.csv
// (tests/mockData.test.js checks them). The ocean profile is MADE UP.

// Jalgaon district, 2025 assessment: [taluka, stage of extraction %], highest first.
export const JALGAON_2025 = [
  ['Raver', 135.34],
  ['Yawal', 109.48],
  ['Chopda', 83.95],
  ['Bhadgaon', 79.03],
  ['Bhusawal', 77.34],
  ['Bodwad', 76.84],
  ['Chalisgaon', 75.45],
  ['Parola', 74.0],
  ['Pachora', 71.07],
  ['Muktainagar', 70.91],
  ['Amalner', 70.51],
  ['Jamner', 70.03],
  ['Erandol', 67.04],
  ['Dharangaon', 55.13],
  ['Jalgaon', 54.31],
]

// District stage % recomputed from the sums of the taluka rows, 2025 assessment.
export const DISTRICT_STAGE_2025 = { Nashik: 57.59, Pune: 63.23 }

// Amravati: the only taluka whose category differs between 2024 and 2025.
export const AMRAVATI_CHANGE = {
  unit: 'Nandgaon',
  from: { category: 'semi_critical', stage: 72.2 },
  to: { category: 'safe', stage: 67.08 },
}

export const SAMPLE_PROFILE = {
  pressure: [5, 10, 20, 30, 50, 75, 100, 150, 200, 300, 400, 500],
  salinity: [36.2, 36.2, 36.3, 36.4, 36.3, 36.1, 35.9, 35.7, 35.6, 35.5, 35.4, 35.3],
}

export const SOURCES = {
  2024: {
    title: 'Maharashtra Ground Water Resource Assessment 2024 (GSDA)',
    url: 'https://gsda.maharashtra.gov.in/wp-content/uploads/2025/11/Maharashtra-GWRE-2024.pdf',
    period: '2024 assessment',
    retrieved_on: '2026-12-27',
  },
  2025: {
    title: 'Maharashtra Ground Water Resource Assessment 2025 (CGWB)',
    url: 'https://cgwb.gov.in/cgwbpnm/download/2114',
    period: '2025 assessment',
    retrieved_on: '2026-12-27',
  },
}
