import React, { useEffect, useRef } from "react";
import "./Toast.css";

// A small pop-up notification that hides itself after a few seconds.
const Toast = ({ message, type = "success", onClose, duration = 4000 }) => {
    const closeRef = useRef(onClose);
    closeRef.current = onClose;

    useEffect(() => {
        if (!message) return undefined;
        const timer = setTimeout(() => closeRef.current(), duration);
        return () => clearTimeout(timer);
    }, [message, duration]);

    if (!message) return null;

    return (
        <div className={`toast toast-${type}`} role={type === "error" ? "alert" : "status"}>
            <span className="toast-icon" aria-hidden="true">{type === "error" ? "!" : "✓"}</span>
            <p>{message}</p>
            <button type="button" onClick={() => closeRef.current()} aria-label="Dismiss notification">×</button>
        </div>
    );
};

export default Toast;
