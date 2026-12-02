import React, { useCallback, useContext, useEffect, useState } from "react";
import API from "../services/api";
import { AuthContext } from "../contexts/AuthContext";
import { useLanguage } from "../contexts/LanguageContext";
import Toast from "../components/Toast";
import "../styles/profile.css";

function Profile() {
    const { user } = useContext(AuthContext);
    const { language, changeLanguage, t } = useLanguage();
    const [form, setForm] = useState({ preferred_language: "", phone: "", medical_history: "", allergies: "", specialization: "", languages: "", experience_years: 0, whatsapp_opt_in: false });
    const [availability, setAvailability] = useState([]);
    const [slot, setSlot] = useState({ weekday: 0, start_time: "09:00", end_time: "17:00", slot_minutes: 30 });
    const [toast, setToast] = useState(null);

    const load = useCallback(async () => {
        if (!user) return;

        const response =
            user.role === "doctor"
                ? await API.getDoctorProfile()
                : await API.getPatientProfile();

        setForm((current) => ({
            ...current,
            ...response.data,
            phone: user.phone || "",
            preferred_language: user.preferred_language || "",
            whatsapp_opt_in: Boolean(user.whatsapp_opt_in),
            languages: (response.data.languages || []).join(", "),
        }));

        if (user.role === "doctor") {
            const availabilityResponse = await API.getAvailability();
            setAvailability(availabilityResponse.data);
        }
    }, [user]);

    useEffect(() => {
        load().catch(() => setToast({ text: "Profile could not be loaded.", type: "error" }));
    }, [load]);

    const save = async (event) => {
        event.preventDefault();
        try {
            await API.updateCurrentUser({ phone: form.phone, preferred_language: form.preferred_language, whatsapp_opt_in: form.whatsapp_opt_in });
            changeLanguage(form.preferred_language || language);
            if (user.role === "doctor") await API.updateDoctorProfile({ specialization: form.specialization, languages: form.languages.split(",").map((item) => item.trim()).filter(Boolean), experience_years: form.experience_years });
            else await API.updatePatientProfile({ medical_history: form.medical_history, allergies: form.allergies });
            setToast({ text: "Your profile is up to date.", type: "success" });
        } catch (error) { setToast({ text: error.response?.data?.error || "Profile could not be saved.", type: "error" }); }
    };
    const addAvailability = async (event) => { event.preventDefault(); try { const response = await API.createAvailability(slot); setAvailability((current) => [...current, response.data]); } catch (error) { setToast({ text: error.response?.data?.detail || "Availability could not be saved.", type: "error" }); } };
    const removeAvailability = async (id) => { await API.deleteAvailability(id); setAvailability((current) => current.filter((item) => item.id !== id)); };

    return <main className="profile-page"><p className="eyebrow">Private profile</p><h1>{user.role === "doctor" ? "Your clinician profile" : "Your health profile"}</h1><Toast message={toast?.text} type={toast?.type} onClose={() => setToast(null)} /><form onSubmit={save} className="profile-form"><label>{t.preferredLanguage}<select value={form.preferred_language || language} onChange={(event) => setForm({ ...form, preferred_language: event.target.value })}><option value="en">English</option><option value="hi">हिन्दी</option><option value="kn">ಕನ್ನಡ</option><option value="ta">தமிழ்</option><option value="te">తెలుగు</option></select></label><label>{t.phone}<input type="tel" autoComplete="tel" value={form.phone || ""} onChange={(event) => setForm({ ...form, phone: event.target.value })} placeholder="+91 9611747867" /></label><label className="whatsapp-consent"><input type="checkbox" checked={Boolean(form.whatsapp_opt_in)} onChange={(event) => setForm({ ...form, whatsapp_opt_in: event.target.checked })} /> {t.whatsappConsent}</label>{user.role === "doctor" ? <><label>Specialization<input value={form.specialization || ""} onChange={(event) => setForm({ ...form, specialization: event.target.value })} /></label><label>Languages, separated by commas<input value={form.languages || ""} onChange={(event) => setForm({ ...form, languages: event.target.value })} /></label><label>Years of experience<input type="number" min="0" value={form.experience_years || 0} onChange={(event) => setForm({ ...form, experience_years: event.target.value })} /></label></> : <><label>Medical history<textarea value={form.medical_history || ""} onChange={(event) => setForm({ ...form, medical_history: event.target.value })} /></label><label>Allergies<textarea value={form.allergies || ""} onChange={(event) => setForm({ ...form, allergies: event.target.value })} /></label></>}<button className="button" type="submit">{t.saveProfile}</button></form>{user.role === "doctor" && <section><h2>Availability</h2><form onSubmit={addAvailability}><select value={slot.weekday} onChange={(event) => setSlot({ ...slot, weekday: Number(event.target.value) })}>{["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].map((day, index) => <option key={day} value={index}>{day}</option>)}</select><input type="time" value={slot.start_time} onChange={(event) => setSlot({ ...slot, start_time: event.target.value })} /><input type="time" value={slot.end_time} onChange={(event) => setSlot({ ...slot, end_time: event.target.value })} /><input type="number" min="15" step="15" value={slot.slot_minutes} onChange={(event) => setSlot({ ...slot, slot_minutes: Number(event.target.value) })} /><button className="button" type="submit">Add hours</button></form>{availability.map((item) => <p key={item.id}>{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][item.weekday]} {item.start_time}–{item.end_time} ({item.slot_minutes} min) <button onClick={() => removeAvailability(item.id)}>Remove</button></p>)}</section>}</main>;
}

export default Profile;
