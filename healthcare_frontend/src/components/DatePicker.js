import React, { useEffect, useRef, useState } from "react";
import "./DatePicker.css";

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const WEEKDAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];

const pad = (number) => String(number).padStart(2, "0");
const toValue = (year, month, day) => `${year}-${pad(month + 1)}-${pad(day)}`;
const parseValue = (value) => {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value || "");
    return match ? { year: Number(match[1]), month: Number(match[2]) - 1, day: Number(match[3]) } : null;
};

// Today's date as "YYYY-MM-DD" in the user's own time zone (toISOString() would use UTC).
export const localToday = () => {
    const now = new Date();
    return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
};

// Date input with a custom frosted calendar. The value is a "YYYY-MM-DD" string, same as <input type="date">.
// You can still type the date directly; the calendar button opens the custom panel.
const DatePicker = ({ id, name, value, onChange, max, autoComplete }) => {
    const today = new Date();
    const todayValue = localToday();
    const selected = parseValue(value);
    const [open, setOpen] = useState(false);
    const [view, setView] = useState("days");
    const [cursor, setCursor] = useState({ year: today.getFullYear(), month: today.getMonth() });
    const wrapperRef = useRef(null);

    // Close the panel when the user clicks outside it or presses Escape.
    useEffect(() => {
        if (!open) return undefined;
        const handleClick = (event) => {
            if (wrapperRef.current && !wrapperRef.current.contains(event.target)) setOpen(false);
        };
        const handleKey = (event) => {
            if (event.key === "Escape") setOpen(false);
        };
        document.addEventListener("mousedown", handleClick);
        document.addEventListener("keydown", handleKey);
        return () => {
            document.removeEventListener("mousedown", handleClick);
            document.removeEventListener("keydown", handleKey);
        };
    }, [open]);

    const togglePanel = () => {
        if (!open) {
            setCursor(selected ? { year: selected.year, month: selected.month } : { year: today.getFullYear(), month: today.getMonth() });
            setView("days");
        }
        setOpen(!open);
    };

    const isDisabled = (dateValue) => Boolean(max) && dateValue > max;

    const pick = (day) => {
        onChange(toValue(cursor.year, cursor.month, day));
        setOpen(false);
    };

    const shiftMonth = (step) => {
        const date = new Date(cursor.year, cursor.month + step, 1);
        setCursor({ year: date.getFullYear(), month: date.getMonth() });
    };

    const renderDays = () => {
        const daysInMonth = new Date(cursor.year, cursor.month + 1, 0).getDate();
        const leadingBlanks = (new Date(cursor.year, cursor.month, 1).getDay() + 6) % 7; // Monday first
        const cells = [];
        for (let blank = 0; blank < leadingBlanks; blank += 1) cells.push(<span key={`blank-${blank}`} />);
        for (let day = 1; day <= daysInMonth; day += 1) {
            const dateValue = toValue(cursor.year, cursor.month, day);
            const classes = ["date-panel-cell", dateValue === value ? "is-selected" : "", dateValue === todayValue ? "is-today" : ""].filter(Boolean).join(" ");
            cells.push(
                <button key={dateValue} type="button" className={classes} disabled={isDisabled(dateValue)} onClick={() => pick(day)} aria-label={`${day} ${MONTHS[cursor.month]} ${cursor.year}`}>
                    {day}
                </button>
            );
        }
        return (
            <>
                <div className="date-panel-weekdays">{WEEKDAYS.map((weekday) => <span key={weekday}>{weekday}</span>)}</div>
                <div className="date-panel-grid date-panel-days">{cells}</div>
            </>
        );
    };

    const renderMonths = () => (
        <div className="date-panel-grid date-panel-wide">
            {MONTHS.map((month, index) => (
                <button key={month} type="button" className={`date-panel-cell ${selected && selected.year === cursor.year && selected.month === index ? "is-selected" : ""}`} onClick={() => { setCursor({ ...cursor, month: index }); setView("days"); }}>
                    {month.slice(0, 3)}
                </button>
            ))}
        </div>
    );

    const firstYear = Math.floor(cursor.year / 12) * 12;
    const renderYears = () => (
        <div className="date-panel-grid date-panel-wide">
            {Array.from({ length: 12 }, (_, index) => firstYear + index).map((year) => (
                <button key={year} type="button" className={`date-panel-cell ${selected && selected.year === year ? "is-selected" : ""}`} disabled={Boolean(max) && `${year}-01-01` > max} onClick={() => { setCursor({ ...cursor, year }); setView("months"); }}>
                    {year}
                </button>
            ))}
        </div>
    );

    const title = view === "days" ? `${MONTHS[cursor.month]} ${cursor.year}` : view === "months" ? `${cursor.year}` : `${firstYear} – ${firstYear + 11}`;
    const step = (direction) => {
        if (view === "days") shiftMonth(direction);
        else if (view === "months") setCursor({ ...cursor, year: cursor.year + direction });
        else setCursor({ ...cursor, year: cursor.year + direction * 12 });
    };

    return (
        <div className="date-field" ref={wrapperRef}>
            <input id={id} name={name} type="date" autoComplete={autoComplete} value={value} max={max} onChange={(event) => onChange(event.target.value)} className="date-field-input" />
            <button type="button" className="date-field-toggle" aria-label="Open calendar" aria-expanded={open} onClick={togglePanel}>
                <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15" rx="2" fill="none" stroke="currentColor" strokeWidth="1.5" /><path d="M3.5 10h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" /></svg>
            </button>
            {open && (
                <div className="date-panel" role="dialog" aria-label="Choose a date">
                    <div className="date-panel-header">
                        <button type="button" className="date-panel-title" onClick={() => setView(view === "days" ? "years" : view === "years" ? "days" : "years")}>
                            {title} <span aria-hidden="true">▾</span>
                        </button>
                        <div className="date-panel-arrows">
                            <button type="button" onClick={() => step(-1)} aria-label="Previous">‹</button>
                            <button type="button" onClick={() => step(1)} aria-label="Next">›</button>
                        </div>
                    </div>
                    {view === "days" && renderDays()}
                    {view === "months" && renderMonths()}
                    {view === "years" && renderYears()}
                    <div className="date-panel-footer">
                        <button type="button" onClick={() => { onChange(""); setOpen(false); }}>Clear</button>
                        <button type="button" disabled={isDisabled(todayValue)} onClick={() => { onChange(todayValue); setOpen(false); }}>Today</button>
                    </div>
                </div>
            )}
        </div>
    );
};

export default DatePicker;
