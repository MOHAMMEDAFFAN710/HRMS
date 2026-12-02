import React, { useContext } from "react";
import { Link } from "react-router-dom";
import { AuthContext } from "../contexts/AuthContext";
import AccountActions from "./AccountActions";
import { useLanguage } from "../contexts/LanguageContext";
import "./CarelinePageHeader.css";

const CarelinePageHeader = () => {
    const { user } = useContext(AuthContext);
    const { language, changeLanguage, t } = useLanguage();

    return (
        <header className="careline-page-header">
            <Link to="/" className="careline-page-brand"><span aria-hidden="true">◌</span> careline</Link>
            <nav aria-label="Main navigation">
                <Link to="/telemedicine">{t.navCare}</Link>
                <Link to="/health-awareness">{t.navHealthAwareness}</Link>
                <Link to="/appointments">{t.navAppointments}</Link>
                <Link to="/profile">{t.navProfile}</Link>
                {user?.role === "doctor" && <Link to="/dataset">{t.navDataset}</Link>}
            </nav>
            <label className="careline-language-select"><span className="sr-only">{t.language}</span><select aria-label={t.language} value={language} onChange={(event) => changeLanguage(event.target.value)}><option value="en">English</option><option value="hi">हिन्दी</option><option value="kn">ಕನ್ನಡ</option><option value="ta">தமிழ்</option><option value="te">తెలుగు</option></select></label><AccountActions />
        </header>
    );
};

export default CarelinePageHeader;