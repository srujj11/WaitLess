import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { createQueue, listMyQueues, updateQueue } from "../api/staffApi";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";

const PREFIX_RE = /^[A-Za-z]{1,3}$/;

export function QueueFormPage() {
  const { queueId } = useParams();
  const isEditing = Boolean(queueId);
  const navigate = useNavigate();
  const { getAuthHeaders } = useAuth();

  const [name, setName] = useState("");
  const [orgName, setOrgName] = useState("");
  const [prefix, setPrefix] = useState("A");
  const [defaultServiceMinutes, setDefaultServiceMinutes] = useState("5");
  const [maxWaiting, setMaxWaiting] = useState("100");
  const [timezone, setTimezone] = useState("Asia/Kolkata");
  const [graceMinutes, setGraceMinutes] = useState("5");
  const [status, setStatus] = useState("OPEN");

  const [loading, setLoading] = useState(isEditing);
  const [loadError, setLoadError] = useState(null);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [confirmClose, setConfirmClose] = useState(false);

  useEffect(() => {
    if (!isEditing) {
      return;
    }
    let cancelled = false;
    async function load() {
      setLoading(true);
      setLoadError(null);
      try {
        const data = await listMyQueues(getAuthHeaders());
        const existing = (data.queues || []).find((q) => q.queueId === queueId);
        if (!existing) {
          throw new Error("Queue not found or not owned by you.");
        }
        if (!cancelled) {
          setName(existing.name);
          setOrgName(existing.orgName);
          setPrefix(existing.prefix);
          setDefaultServiceMinutes(String(existing.defaultServiceMinutes));
          setMaxWaiting(String(existing.maxWaiting));
          setTimezone(existing.timezone);
          setGraceMinutes(String(existing.graceMinutes));
          setStatus(existing.status);
        }
      } catch (err) {
        if (!cancelled) {
          setLoadError(err);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [getAuthHeaders, isEditing, queueId]);

  async function handleSubmit(event) {
    event.preventDefault();
    const cleanName = name.trim();
    const cleanOrg = orgName.trim();
    const cleanPrefix = prefix.trim().toUpperCase();
    const serviceNum = Number(defaultServiceMinutes);
    const maxWaitNum = Number(maxWaiting);
    const graceNum = Number(graceMinutes);

    if (!cleanName || cleanName.length > 80) {
      setFormError("Queue name is required (1 to 80 characters).");
      return;
    }
    if (!cleanOrg || cleanOrg.length > 80) {
      setFormError("Organisation name is required (1 to 80 characters).");
      return;
    }
    if (!PREFIX_RE.test(cleanPrefix)) {
      setFormError("Prefix must be 1 to 3 letters (e.g. A or OPD).");
      return;
    }
    if (!Number.isInteger(serviceNum) || serviceNum < 1 || serviceNum > 120) {
      setFormError("Average service minutes must be between 1 and 120.");
      return;
    }
    if (!Number.isInteger(maxWaitNum) || maxWaitNum < 1 || maxWaitNum > 500) {
      setFormError("Max waiting must be between 1 and 500.");
      return;
    }
    if (!Number.isInteger(graceNum) || graceNum < 1 || graceNum > 60) {
      setFormError("Grace minutes must be between 1 and 60.");
      return;
    }
    if (!timezone.trim()) {
      setFormError("Timezone is required.");
      return;
    }

    setFormError("");
    setSaving(true);
    const payload = {
      name: cleanName,
      orgName: cleanOrg,
      prefix: cleanPrefix,
      defaultServiceMinutes: serviceNum,
      maxWaiting: maxWaitNum,
      timezone: timezone.trim(),
      graceMinutes: graceNum,
    };

    try {
      if (isEditing) {
        await updateQueue(queueId, payload, getAuthHeaders());
        navigate(`/staff/queues/${encodeURIComponent(queueId)}`);
      } else {
        const created = await createQueue(payload, getAuthHeaders());
        navigate(`/staff/queues/${encodeURIComponent(created.queueId)}`);
      }
    } catch (err) {
      setFormError(err?.message || "Could not save queue.");
    } finally {
      setSaving(false);
    }
  }

  async function handleStatusChange(nextStatus) {
    setFormError("");
    setSaving(true);
    try {
      const updated = await updateQueue(
        queueId,
        { status: nextStatus },
        getAuthHeaders()
      );
      setStatus(updated.status);
      setConfirmClose(false);
    } catch (err) {
      setFormError(err?.message || "Could not update queue status.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <Spinner label="Loading queue settings..." />;
  }

  if (loadError) {
    return (
      <div className="stack-md">
        <ErrorMessage message={loadError.message} />
        <Link className="ui-btn ui-btn--secondary" to="/staff">
          Back to dashboard
        </Link>
      </div>
    );
  }

  return (
    <div className="stack-md">
      <div className="row-between">
        <h1 style={{ margin: 0 }}>
          {isEditing ? "Queue Settings" : "Create Queue"}
        </h1>
        <Link className="ui-btn ui-btn--secondary" to="/staff">
          Back
        </Link>
      </div>

      {isEditing && (
        <Card className="stack-sm">
          <div className="row-between">
            <strong>Queue status</strong>
            <StatusBadge status={status} />
          </div>
          <div className="row-between">
            <Button
              variant="secondary"
              disabled={saving || status === "OPEN"}
              onClick={() => handleStatusChange("OPEN")}
            >
              Open
            </Button>
            <Button
              variant="secondary"
              disabled={saving || status === "PAUSED"}
              onClick={() => handleStatusChange("PAUSED")}
            >
              Pause
            </Button>
            <Button
              variant="danger"
              disabled={saving || status === "CLOSED"}
              onClick={() => setConfirmClose(true)}
            >
              Close
            </Button>
          </div>
          {confirmClose && (
            <div className="ui-banner ui-banner--danger">
              <strong>Close this queue?</strong>
              <p style={{ margin: 0 }}>
                Visitors will not be able to join until you reopen it.
              </p>
              <div className="row-between">
                <Button
                  variant="secondary"
                  onClick={() => setConfirmClose(false)}
                >
                  Cancel
                </Button>
                <Button
                  variant="danger"
                  loading={saving}
                  onClick={() => handleStatusChange("CLOSED")}
                >
                  Confirm close
                </Button>
              </div>
            </div>
          )}
        </Card>
      )}

      <Card>
        <form className="stack-md" onSubmit={handleSubmit} noValidate>
          <div className="ui-field">
            <label className="ui-label" htmlFor="q-name">
              Queue name *
            </label>
            <input
              id="q-name"
              className="ui-input"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Dr. Rao OPD"
            />
          </div>

          <div className="ui-field">
            <label className="ui-label" htmlFor="q-org">
              Organisation name *
            </label>
            <input
              id="q-org"
              className="ui-input"
              value={orgName}
              onChange={(e) => setOrgName(e.target.value)}
              placeholder="e.g. City Clinic"
            />
          </div>

          <div className="form-grid-2">
            <div className="ui-field">
              <label className="ui-label" htmlFor="q-prefix">
                Prefix (1–3 letters)
              </label>
              <input
                id="q-prefix"
                className="ui-input"
                maxLength={3}
                value={prefix}
                onChange={(e) => setPrefix(e.target.value)}
              />
            </div>

            <div className="ui-field">
              <label className="ui-label" htmlFor="q-service-min">
                Avg service (min)
              </label>
              <input
                id="q-service-min"
                className="ui-input"
                type="number"
                min={1}
                max={120}
                value={defaultServiceMinutes}
                onChange={(e) => setDefaultServiceMinutes(e.target.value)}
              />
            </div>

            <div className="ui-field">
              <label className="ui-label" htmlFor="q-max-wait">
                Max waiting
              </label>
              <input
                id="q-max-wait"
                className="ui-input"
                type="number"
                min={1}
                max={500}
                value={maxWaiting}
                onChange={(e) => setMaxWaiting(e.target.value)}
              />
            </div>

            <div className="ui-field">
              <label className="ui-label" htmlFor="q-grace">
                Grace time (min)
              </label>
              <input
                id="q-grace"
                className="ui-input"
                type="number"
                min={1}
                max={60}
                value={graceMinutes}
                onChange={(e) => setGraceMinutes(e.target.value)}
              />
            </div>
          </div>

          <div className="ui-field">
            <label className="ui-label" htmlFor="q-tz">
              Timezone
            </label>
            <input
              id="q-tz"
              className="ui-input"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
            />
          </div>

          {formError && <ErrorMessage title="Cannot save queue" message={formError} />}

          <Button type="submit" fullWidth loading={saving}>
            {isEditing ? "Save changes" : "Create queue"}
          </Button>
        </form>
      </Card>
    </div>
  );
}
