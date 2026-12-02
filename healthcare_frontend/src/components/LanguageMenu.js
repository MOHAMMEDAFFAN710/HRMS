import React, { useEffect, useRef, useState } from "react";
import { useLanguage } from "../contexts/LanguageContext";
import "./LanguageMenu.css";

export const LANGUAGES = [
    { code: "en", label: "English" },
    { code: "hi", label: "हिन्दी" },
    { code: "kn", label: "ಕನ್ನಡ" },
    { code: "ta", label: "தமிழ்" },
    { code: "te", label: "తెలుగు" },
];

// A custom dropdown instead of a native <select>, so the open list can be see-through.
const LanguageMenu = ({ className = "" }) => {
    const { language, changeLanguage, t } = useLanguage();
    const [open, setOpen] = useState(false);
    const menuRef = useRef(null);
    const current = LANGUAGES.find((item) => item.code === language) || LANGUAGES[0];

    // Close the list when the user clicks outside it or presses Escape.
    useEffect(() => {
        if (!open) return undefined;
        const handleClick = (event) => {
            if (menuRef.current && !menuRef.current.contains(event.target)) setOpen(false);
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

    const choose = (code) => {
        changeLanguage(code);
        setOpen(false);
    };

    return (
        <div className={`language-menu ${className}`.trim()} ref={menuRef}>
            <button
                type="button"
                className="language-menu-trigger"
                aria-haspopup="listbox"
                aria-expanded={open}
                aria-label={t.language}
                onClick={() => setOpen((value) => !value)}
            >
                {current.label} <span aria-hidden="true">▾</span>
            </button>
            {open && (
                <ul className="language-menu-list" role="listbox" aria-label={t.language}>
                    {LANGUAGES.map((item) => (
                        <li key={item.code} role="option" aria-selected={item.code === language}>
                            <button type="button" onClick={() => choose(item.code)}>{item.label}</button>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
};

export default LanguageMenu;
