import React, { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import "./Navbar.css";

const Navbar = ({ toggleDarkMode, darkMode }) => {
  const [menuOpen, setMenuOpen] = useState(false);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const location = useLocation();

  const closeMenu = () => setMenuOpen(false);
  const activeClass = (path) => location.pathname === path ? "nav-active" : "";

  return (
    <header className="navbar">
      <div className="logo">
        <Link to="/" onClick={closeMenu}>🏥 Careline</Link>
      </div>

      <button
        type="button"
        className="hamburger"
        aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
        aria-expanded={menuOpen}
        onClick={() => setMenuOpen((open) => !open)}
      >
        {menuOpen ? "×" : "☰"}
      </button>

      <nav className={menuOpen ? "nav open" : "nav"}>
        <ul>
          <li><Link className={activeClass("/")} to="/" onClick={closeMenu}>Home</Link></li>
          <li><Link className={activeClass("/appointments")} to="/appointments" onClick={closeMenu}>Appointments</Link></li>
          <li><Link className={activeClass("/analytics")} to="/analytics" onClick={closeMenu}>Analytics</Link></li>
          <li
            className="dropdown"
            onMouseEnter={() => setDropdownOpen(true)}
            onMouseLeave={() => setDropdownOpen(false)}
          >
            <Link to="/telemedicine" className="dropdown-toggle" onClick={closeMenu}>Telemedicine ⏷</Link>
            {dropdownOpen && (
              <ul className="dropdown-menu">
                <li><Link to="/video-consult" onClick={closeMenu}>📹 Video Consult</Link></li>
                <li><Link to="/chat-consult" onClick={closeMenu}>💬 Chat Consult</Link></li>
              </ul>
            )}
          </li>
        </ul>
      </nav>

      <button type="button" className="dark-mode-toggle" onClick={toggleDarkMode}>
        {darkMode ? "🌞 Light Mode" : "🌙 Dark Mode"}
      </button>
    </header>
  );
};

export default Navbar;
