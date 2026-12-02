import React, { useContext } from "react";
import { Link } from "react-router-dom";
import { AuthContext } from "../contexts/AuthContext";
import AccountMenu from "./AccountMenu";
import LanguageMenu from "./LanguageMenu";
import { useLanguage } from "../contexts/LanguageContext";
import "./CarelinePageHeader.css";

const CarelinePageHeader = () => {
    const { user } = useContext(AuthContext);
    const { t } = useLanguage();

    return (
        <header className="careline-page-header">
            <Link to="/" className="careline-page-brand"><span aria-hidden="true">◌</span> careline</Link>
            <nav aria-label="Main navigation">
                <Link to="/telemedicine">{t.navCare}</Link>
                <Link to="/health-awareness">{t.navHealthAwareness}</Link>
                <Link to="/appointments">{t.navAppointments}</Link>
                {user?.role === "doctor" && <Link to="/dataset">{t.navDataset}</Link>}
                {user?.role === "doctor" && <Link to="/model-insights">{t.navInsights}</Link>}
            </nav>
            <div className="careline-header-tools">
                <LanguageMenu className="careline-header-language" />
                <AccountMenu />
            </div>
        </header>
    );
};

export default CarelinePageHeader;