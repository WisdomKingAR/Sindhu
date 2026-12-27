// Every groundwater figure in the mock must match the extracted report tables.
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import {
  AMRAVATI_CHANGE,
  DISTRICT_STAGE_2025,
  JALGAON_2025,
} from '../src/shared/api/mockData.js'

function load(year) {
  const file = resolve(process.cwd(), `../data/tables/maharashtra_${year}_taluka.csv`)
  const [header, ...lines] = readFileSync(file, 'utf-8').trim().split(/\r?\n/)
  const names = header.split(',')
  return lines.map((line) => Object.fromEntries(line.split(',').map((cell, i) => [names[i], cell])))
}

const y2024 = load(2024)
const y2025 = load(2025)
const inDistrict = (rows, district) => rows.filter((row) => row.district === district)

describe('mock figures', () => {
  it('lists every Jalgaon taluka with its published stage, highest first', () => {
    const expected = inDistrict(y2025, 'Jalgaon')
      .map((row) => [row.unit, Number(row.stage_pct)])
      .sort((a, b) => b[1] - a[1])
    expect(JALGAON_2025).toEqual(expected)
  })

  it.each(Object.entries(DISTRICT_STAGE_2025))('recomputes %s from sums', (district, stage) => {
    const rows = inDistrict(y2025, district)
    const sum = (key) => rows.reduce((total, row) => total + Number(row[key]), 0)
    expect(Number(((100 * sum('extract_total_ham')) / sum('extractable_ham')).toFixed(2))).toBe(stage)
  })

  it('has the only category change in Amravati, on the same assessment unit', () => {
    const before = inDistrict(y2024, 'Amravati')
    const changed = inDistrict(y2025, 'Amravati').filter((row) => {
      const old = before.find((o) => o.unit === row.unit)
      return old.category !== row.category
    })
    expect(before).toHaveLength(14)
    expect(changed.map((row) => row.unit)).toEqual([AMRAVATI_CHANGE.unit])
    const old = before.find((o) => o.unit === AMRAVATI_CHANGE.unit)
    expect([old.category, Number(old.stage_pct)]).toEqual([AMRAVATI_CHANGE.from.category, AMRAVATI_CHANGE.from.stage])
    expect([changed[0].category, Number(changed[0].stage_pct)]).toEqual([AMRAVATI_CHANGE.to.category, AMRAVATI_CHANGE.to.stage])
    expect(changed[0].assessed_as).toBe(old.assessed_as)
  })
})
