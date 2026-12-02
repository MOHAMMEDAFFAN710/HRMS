import React, { useCallback, useContext, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import API from "../services/api";
import { AuthContext } from "../contexts/AuthContext";
import "../styles/Appointment.css";
import "../styles/profile.css";
import "../styles/AppointmentFlow.css";

const rowsFrom = (data) =>
  Array.isArray(data) ? data : data?.results || data?.appointments || [];

const prettyStatus = (value) =>
  String(value || "BOOKED").replaceAll("_", " ");

const formatDate = (value) => {
  if (!value) return "Time not scheduled";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "Time not scheduled"
    : date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
};

const getError = (error) =>
  error?.response?.data?.detail ||
  error?.response?.data?.error ||
  error?.response?.data?.message ||
  error?.message ||
  "The request could not be completed.";

export default function AppointmentList() {
  const { user } = useContext(AuthContext);
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const isDoctor = user?.role === "doctor";

  const load = useCallback(async () => {
    setError("");
    try {
      const { data } = await API.getAppointments();
      const list = rowsFrom(data);
      list.sort((a, b) => new Date(a.start_at || 0) - new Date(b.start_at || 0));
      setAppointments(list);
    } catch (requestError) {
      setError(getError(requestError));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const transition = async (appointment, nextStatus) => {
    if (busyId !== null) return;
    setBusyId(appointment.id);
    setError("");
    setNotice("");
    try {
      await API.transitionAppointment(appointment.id, nextStatus);
      setNotice(
        nextStatus === "CONFIRMED"
          ? "Appointment approved."
          : nextStatus === "CANCELLED"
          ? "Appointment cancelled."
          : "Appointment updated."
      );
      await load();
    } catch (requestError) {
      setError(getError(requestError));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <main className="appoint-main">
      <header className="appointment-top">
        <div>
          <p className="eyebrow">
            {isDoctor ? "Clinical schedule" : "Your care timeline"}
          </p>
          <h1>Appointments</h1>
          <p>
            {isDoctor
              ? "Review requests, approve appointments, and open consultations."
              : "Open an appointment to review its status and consultation details."}
          </p>
        </div>
        {!isDoctor && (
          <Link className="button" to="/telemedicine">
            Find a clinician
          </Link>
        )}
        {isDoctor && (
          <button type="button" className="button" onClick={load} disabled={loading}>
            Refresh
          </button>
        )}
      </header>

      {error && <p role="alert" className="appointment-list-error">{error}</p>}
      {notice && <p role="status" className="appointment-list-notice">{notice}</p>}

      {loading ? (
        <p aria-live="polite">Loading appointments…</p>
      ) : (
        <div className="appointment-list">
          {appointments.map((appointment) => {
            const status = String(appointment.status || "BOOKED").toUpperCase();
            const patient = appointment.patient?.user || appointment.patient_user || appointment.patient;
            const doctor = appointment.doctor?.user || appointment.doctor_user || appointment.doctor;
            const personName = isDoctor
              ? patient?.first_name || patient?.username || "Patient"
              : `Dr. ${doctor?.last_name || doctor?.first_name || doctor?.username || "Clinician"}`;
            const pending = status === "BOOKED";
            const canJoin = ["CONFIRMED", "IN_PROGRESS"].includes(status);
            const terminal = ["CANCELLED", "COMPLETED", "REJECTED"].includes(status);

            return (
              <article className="appointment-row" key={appointment.id}>
                <Link
                  className="appointment-row-main"
                  to={`/appointments/${appointment.id}`}
                  aria-label={`Open appointment with ${personName}, ${formatDate(appointment.start_at)}`}
                >
                  <strong>{formatDate(appointment.start_at)}</strong>
                  <span>{isDoctor ? `Patient: ${personName}` : personName}</span>
                  <small>{appointment.reason || appointment.reason_for_visit || "Telehealth consultation"}</small>
                  <small>Open appointment details ↗</small>
                </Link>

                <div className="appointment-row-actions">
                  <b className={`status status-${status.toLowerCase()}`}>
                    {prettyStatus(status)}
                  </b>

                  {isDoctor && pending && (
                    <>
                      <button
                        type="button"
                        disabled={busyId !== null}
                        onClick={() => transition(appointment, "CONFIRMED")}
                      >
                        {busyId === appointment.id ? "Saving…" : "Approve"}
                      </button>
                      <button
                        type="button"
                        className="secondary"
                        disabled={busyId !== null}
                        onClick={() => transition(appointment, "CANCELLED")}
                      >
                        Reject
                      </button>
                    </>
                  )}

                  {!terminal && ["BOOKED", "CONFIRMED"].includes(status) && (
                    <button
                      type="button"
                      className="secondary"
                      disabled={busyId !== null}
                      onClick={() => transition(appointment, "CANCELLED")}
                    >
                      Cancel
                    </button>
                  )}

                  {canJoin && (
                    <Link
                      className="appointment-call-link"
                      to={`/video-consult?appointment=${encodeURIComponent(appointment.id)}`}
                    >
                      Open video consultation <span aria-hidden="true">↗</span>
                    </Link>
                  )}
                </div>
              </article>
            );
          })}

          {!appointments.length && (
            <p>No appointments are scheduled yet.</p>
          )}
        </div>
      )}
    </main>
  );
}
