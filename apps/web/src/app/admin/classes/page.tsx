"use client";

import type { AcademicClass } from "@smartstudy/shared-types";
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

export default function AdminClassesPage() {
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [gradeNumber, setGradeNumber] = useState("8");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadClasses = useCallback(async () => {
    setLoading(true);
    try {
      setClasses(await adminApi.listClasses());
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadClasses();
  }, [loadClasses]);

  const resetForm = () => {
    setEditingId(null);
    setName("");
    setGradeNumber("8");
    setIsActive(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setSaving(true);
    try {
      const payload = { name, grade_number: Number(gradeNumber), is_active: isActive };
      if (editingId) {
        await adminApi.updateClass(editingId, payload);
        setSuccess("Class updated.");
      } else {
        await adminApi.createClass(payload);
        setSuccess("Class created.");
      }
      resetForm();
      await loadClasses();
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
      await adminApi.deleteClass(id);
      setSuccess("Class deleted.");
      await loadClasses();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">Classes</h1>
          <p className="mt-1 text-sm text-brand-muted">
            Configure academic grades available on SmartStudy AI.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        <Card>
          <CardHeader>
            <CardTitle>{editingId ? "Edit Class" : "Add New Class"}</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1.5 sm:col-span-2">
                <Label htmlFor="class_name">Class Name</Label>
                <Input
                  id="class_name"
                  placeholder="e.g., Class 11"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="grade_number">Grade Number</Label>
                <Input
                  id="grade_number"
                  type="number"
                  min={1}
                  max={12}
                  value={gradeNumber}
                  onChange={(e) => setGradeNumber(e.target.value)}
                  required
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
                    {editingId ? "Save Changes" : "Add Class"}
                  </Button>
                </div>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Configured Classes ({classes.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <Spinner label="Loading classes..." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                    <tr>
                      <th className="py-3 pr-4">Class Name</th>
                      <th className="py-3 pr-4">Grade</th>
                      <th className="py-3 pr-4">Status</th>
                      <th className="py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-cream-dark/60">
                    {classes.map((cls) => (
                      <tr key={cls.id}>
                        <td className="py-3 pr-4 font-bold">{cls.name}</td>
                        <td className="py-3 pr-4">Grade {cls.grade_number}</td>
                        <td className="py-3 pr-4">
                          <Badge variant={cls.is_active ? "green" : "cream"}>
                            {cls.is_active ? "Active" : "Inactive"}
                          </Badge>
                        </td>
                        <td className="py-3 text-right">
                          <div className="inline-flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                setEditingId(cls.id);
                                setName(cls.name);
                                setGradeNumber(String(cls.grade_number));
                                setIsActive(cls.is_active);
                              }}
                            >
                              <Pencil className="h-3.5 w-3.5" />
                              Edit
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="text-red-600 hover:bg-red-50"
                              onClick={() => void handleDelete(cls.id)}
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
