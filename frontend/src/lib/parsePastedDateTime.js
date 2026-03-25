/**
 * Parses pasted text into date/time values for form fields.
 * Supports common formats:
 *   Date: 2024-03-24, 24/03/2024, 03/24/2024, 24-03-2024, 24.03.2024, Mar 24 2024, etc.
 *   Time: 14:30, 14:30:00, 2:30 PM, 02:30PM
 *   DateTime: any date + time combo separated by space or T
 */

const MONTH_NAMES = {
  jan: "01", fev: "02", mar: "03", abr: "04", mai: "05", jun: "06",
  jul: "07", ago: "08", set: "09", out: "10", nov: "11", dez: "12",
  // English
  feb: "02", apr: "04", may: "05", aug: "08", sep: "09", oct: "10", dec: "12",
  january: "01", february: "02", march: "03", april: "04", june: "06",
  july: "07", august: "08", september: "09", october: "10", november: "11", december: "12",
  janeiro: "01", fevereiro: "02", março: "03", abril: "04", maio: "05", junho: "06",
  julho: "07", agosto: "08", setembro: "09", outubro: "10", novembro: "11", dezembro: "12",
};

function pad(n) {
  return String(n).padStart(2, "0");
}

function parseTime(str) {
  if (!str) return null;
  str = str.trim();

  // 14:30:00 or 14:30
  let m = str.match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?$/);
  if (m) {
    const h = parseInt(m[1], 10);
    const min = parseInt(m[2], 10);
    if (h >= 0 && h <= 23 && min >= 0 && min <= 59) {
      return `${pad(h)}:${pad(min)}`;
    }
  }

  // 2:30 PM / 2:30PM
  m = str.match(/^(\d{1,2}):(\d{2})\s*(am|pm)$/i);
  if (m) {
    let h = parseInt(m[1], 10);
    const min = parseInt(m[2], 10);
    const isPM = m[3].toLowerCase() === "pm";
    if (h === 12) h = isPM ? 12 : 0;
    else if (isPM) h += 12;
    if (h >= 0 && h <= 23 && min >= 0 && min <= 59) {
      return `${pad(h)}:${pad(min)}`;
    }
  }

  return null;
}

function isValidDate(year, month, day) {
  const y = parseInt(year, 10);
  const m = parseInt(month, 10);
  const d = parseInt(day, 10);
  if (m < 1 || m > 12 || d < 1 || d > 31 || y < 1900 || y > 2100) return false;
  const date = new Date(y, m - 1, d);
  return date.getFullYear() === y && date.getMonth() === m - 1 && date.getDate() === d;
}

function parseDate(str) {
  if (!str) return null;
  str = str.trim();

  // ISO: 2024-03-24
  let m = str.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  if (m && isValidDate(m[1], m[2], m[3])) {
    return `${m[1]}-${pad(m[2])}-${pad(m[3])}`;
  }

  // DD/MM/YYYY or DD-MM-YYYY or DD.MM.YYYY (BR/EU format — day first)
  m = str.match(/^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})$/);
  if (m) {
    const a = parseInt(m[1], 10);
    const b = parseInt(m[2], 10);
    const year = m[3];
    // Try DD/MM/YYYY first (BR standard)
    if (isValidDate(year, b, a)) {
      return `${year}-${pad(b)}-${pad(a)}`;
    }
    // Fallback MM/DD/YYYY
    if (isValidDate(year, a, b)) {
      return `${year}-${pad(a)}-${pad(b)}`;
    }
  }

  // MM/DD/YYYY where month > 12 disambiguates
  // Already handled above

  // Named month: "Mar 24, 2024" or "24 Mar 2024" or "March 24, 2024"
  m = str.match(/^(\d{1,2})\s+(?:de\s+)?(\w+)(?:\s+(?:de\s+))?(\d{4})$/i);
  if (m) {
    const monthKey = m[2].toLowerCase();
    const month = MONTH_NAMES[monthKey];
    if (month && isValidDate(m[3], month, m[1])) {
      return `${m[3]}-${month}-${pad(m[1])}`;
    }
  }

  m = str.match(/^(\w+)\s+(\d{1,2}),?\s+(\d{4})$/i);
  if (m) {
    const monthKey = m[1].toLowerCase();
    const month = MONTH_NAMES[monthKey];
    if (month && isValidDate(m[3], month, m[2])) {
      return `${m[3]}-${month}-${pad(m[2])}`;
    }
  }

  return null;
}

/**
 * Parse a pasted string and return the relevant values based on input type.
 * @param {string} text - The pasted text
 * @param {"date"|"time"|"datetime-local"} inputType - The input type
 * @returns {{ date?: string, time?: string } | null}
 */
export function parsePastedDateTime(text, inputType) {
  if (!text) return null;
  text = text.trim().replace(/\s+/g, " ");

  if (inputType === "time") {
    const time = parseTime(text);
    return time ? { time } : null;
  }

  if (inputType === "date") {
    const date = parseDate(text);
    return date ? { date } : null;
  }

  // datetime-local: try to split into date + time
  if (inputType === "datetime-local") {
    // ISO datetime: 2024-03-24T14:30:00 or 2024-03-24T14:30
    let m = text.match(/^(.+?)[T\s](\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:am|pm))?)$/i);
    if (m) {
      const date = parseDate(m[1]);
      const time = parseTime(m[2]);
      if (date && time) return { date, time, datetime: `${date}T${time}` };
      if (date) return { date, datetime: `${date}T00:00` };
    }
    // Try as date only
    const date = parseDate(text);
    if (date) return { date, datetime: `${date}T00:00` };
  }

  return null;
}
