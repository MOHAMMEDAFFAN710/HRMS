import React, { useContext, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AuthContext } from "../contexts/AuthContext";
import { useLanguage } from "../contexts/LanguageContext";
import "./AccountMenu.css";

// Header button with the user's name; opens a small menu with Profile and Log out.
const AccountMenu = () => {
    const { user, logout } = useContext(AuthContext);
    const { t } = useLanguage();
    const navigate = useNavigate();
    const [open, setOpen] = useState(false);
    const menuRef = useRef(null);

    // Close the menu when the user clicks outside it or presses Escape.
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

    if (!user) return null;

    const name = user.first_name || user.username;

    const signOut = async () => {
        setOpen(false);
        await logout();
        navigate("/login", { replace: true });
    };

    return (
        <div className="account-menu" ref={menuRef}>
            <button
                type="button"
                className="account-menu-trigger"
                aria-haspopup="menu"
                aria-expanded={open}
                onClick={() => setOpen((value) => !value)}
            >
                <span className="account-menu-avatar" aria-hidden="true">{name.charAt(0).toUpperCase()}</span>
                <span className="account-menu-name">{name}</span>
                <span className="account-menu-caret" aria-hidden="true">▾</span>
            </button>
            {open && (
                <div className="account-menu-list" role="menu">
                    <p className="account-menu-email">{user.username}</p>
                    <Link to="/profile" role="menuitem" onClick={() => setOpen(false)}>{t.navProfile}</Link>
                    <button type="button" role="menuitem" onClick={signOut}>Log out</button>
                </div>
            )}
        </div>
    );
};

export default AccountMenu;
