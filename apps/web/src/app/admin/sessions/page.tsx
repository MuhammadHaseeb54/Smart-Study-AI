"use client";

import type { AcademicSession } from "@smartstudy/shared-types";
import { Pencil, Plus, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { adminApi, getApiErrorMessage } from "@/lib/api-client";
import { formatDateReadable } from "@/lib/utils";

export default function AdminSessionsPage() {
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    try {
      setSessions(await adminApi.listSessions());
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  const resetForm = () => {
    setEditingId(null);
    setName("");
    setStartDate("");
    setEndDate("");
    setIsActive(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setSaving(true);
    try {
      const payload = {
        name,
        start_date: startDate || null,
        end_date: endDate || null,
        is_active: isActive,
      };
      if (editingId) {
        await adminApi.updateSession(editingId, payload);
        setSuccess("Academic session updated.");
      } else {
        await adminApi.createSession(payload);
        setSuccess("Academic session added.");
      }
      resetForm();
      await loadSessions();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    setError(null);
    setSuccess(null);
    try {
      await adminApi.deleteSession(id);
      setSuccess("Academic session deleted.");
      await loadSessions();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">
            Academic Sessions
          </h1>
          <p className="mt-1 text-sm text-brand-muted">
            Manage academic years available to students during onboarding and profile updates.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        <Card>
          <CardHeader>
            <CardTitle>{editingId ? "Edit Academic Session" : "Add Academic Session"}</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1.5">
                <Label htmlFor="session_name">Session Name</Label>
                <Input
                  id="session_name"
                  placeholder="e.g., 2027-2028"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="start_date">Start Date (Optional)</Label>
                <Input
                  id="start_date"
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="end_date">End Date (Optional)</Label>
                <Input
                  id="end_date"
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                />
              </div>
              <div className="flex items-center justify-between sm:col-span-3">
                <label className="flex items-center gap-2 text-sm font-medium">
                  <input
                    type="checkbox"
                    checked={isActive}
                    onChange={(e) => setIsActive(e.target.checked)}
                    className="h-4 w-4 accent-brand-blue"
                  />
                  Active
                </label>
                <div className="flex gap-2">
                  {editingId ? (
                    <Button type="button" variant="outline" onClick={resetForm}>
                      Cancel
                    </Button>
                  ) : null}
                  <Button type="submit" disabled={saving}>
                    <Plus className="h-4 w-4" />
                    {editingId ? "Save Changes" : "Add Session"}
                  </Button>
                </div>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Configured Sessions ({sessions.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <Spinner label="Loading sessions..." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                    <tr>
                      <th className="py-3 pr-4">Session</th>
                      <th className="py-3 pr-4">Start Date</th>
                      <th className="py-3 pr-4">End Date</th>
                      <th className="py-3 pr-4">Status</th>
                      <th className="py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-cream-dark/60">
                    {sessions.map((sess) => (
                      <tr key={sess.id}>
                        <td className="py-3 pr-4 font-bold">{sess.name}</td>
                        <td className="py-3 pr-4">{formatDateReadable(sess.start_date)}</td>
                        <td className="py-3 pr-4">{formatDateReadable(sess.end_date)}</td>
                        <td className="py-3 pr-4">
                          <Badge variant={sess.is_active ? "green" : "cream"}>
                            {sess.is_active ? "Active" : "Inactive"}
                          </Badge>
                        </td>
                        <td className="py-3 text-right">
                          <div className="inline-flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                setEditingId(sess.id);
                                setName(sess.name);
                                setStartDate(sess.start_date ?? "");
                                setEndDate(sess.end_date ?? "");
                                setIsActive(sess.is_active);
                              }}
                            >
                              <Pencil className="h-3.5 w-3.5" />
                              Edit
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="text-red-600 hover:bg-red-50"
                              onClick={() => void handleDelete(sess.id)}
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AdminShell>
  );
}
