"use client";

import type { AcademicClass, EducationBoard, Subject } from "@smartstudy/shared-types";
import { Pencil, Plus, Trash2 } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { adminApi, getApiErrorMessage } from "@/lib/api-client";

export default function AdminSubjectsPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [filterClassId, setFilterClassId] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [classId, setClassId] = useState("");
  const [boardId, setBoardId] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [subList, clsList, brdList] = await Promise.all([
        adminApi.listSubjects({ class_id: filterClassId || undefined }),
        adminApi.listClasses(),
        adminApi.listBoards(),
      ]);
      setSubjects(subList);
      setClasses(clsList);
      setBoards(brdList);
      if (clsList.length > 0) {
        setClassId((prev) => prev || clsList[0].id);
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [filterClassId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const classMap = useMemo(() => new Map(classes.map((c) => [c.id, c.name])), [classes]);
  const boardMap = useMemo(() => new Map(boards.map((b) => [b.id, b.name])), [boards]);

  const resetForm = () => {
    setEditingId(null);
    setName("");
    setCode("");
    setBoardId("");
    setIsActive(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setSaving(true);
    try {
      if (editingId) {
        await adminApi.updateSubject(editingId, {
          class_id: classId,
          board_id: boardId || null,
          clear_board_id: !boardId,
          name,
          code: code.trim() || null,
          is_active: isActive,
        });
        setSuccess("Subject updated.");
      } else {
        await adminApi.createSubject({
          class_id: classId,
          board_id: boardId || null,
          name,
          code: code.trim() || null,
          is_active: isActive,
        });
        setSuccess("Subject created.");
      }
      resetForm();
      await loadAll();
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
      await adminApi.deleteSubject(id);
      setSuccess("Subject deleted.");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">Subjects</h1>
          <p className="mt-1 text-sm text-brand-muted">
            Configure subjects per class. Assign to All Boards or target a specific board.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        <Card>
          <CardHeader>
            <CardTitle>{editingId ? "Edit Subject" : "Add New Subject"}</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-1.5">
                <Label htmlFor="subject_class">Class</Label>
                <select
                  id="subject_class"
                  value={classId}
                  onChange={(e) => setClassId(e.target.value)}
                  required
                  className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                >
                  {classes.map((cls) => (
                    <option key={cls.id} value={cls.id}>
                      {cls.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="subject_board">Board Scope</Label>
                <select
                  id="subject_board"
                  value={boardId}
                  onChange={(e) => setBoardId(e.target.value)}
                  className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                >
                  <option value="">All Boards (Common Curriculum)</option>
                  {boards.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name} only
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="subject_name">Subject Name</Label>
                <Input
                  id="subject_name"
                  placeholder="e.g., Physics"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="subject_code">Code (Optional)</Label>
                <Input
                  id="subject_code"
                  placeholder="e.g., PHY-9"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                />
              </div>

              <div className="flex items-center justify-between sm:col-span-2 lg:col-span-4">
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
                    {editingId ? "Save Changes" : "Add Subject"}
                  </Button>
                </div>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <CardTitle>Configured Subjects ({subjects.length})</CardTitle>
            <select
              value={filterClassId}
              onChange={(e) => setFilterClassId(e.target.value)}
              className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
            >
              <option value="">Filter: All Classes</option>
              {classes.map((cls) => (
                <option key={cls.id} value={cls.id}>
                  {cls.name}
                </option>
              ))}
            </select>
          </CardHeader>
          <CardContent>
            {loading ? (
              <Spinner label="Loading subjects..." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                    <tr>
                      <th className="py-3 pr-4">Subject</th>
                      <th className="py-3 pr-4">Code</th>
                      <th className="py-3 pr-4">Class</th>
                      <th className="py-3 pr-4">Board Scope</th>
                      <th className="py-3 pr-4">Status</th>
                      <th className="py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-cream-dark/60">
                    {subjects.map((sub) => (
                      <tr key={sub.id}>
                        <td className="py-3 pr-4 font-bold">{sub.name}</td>
                        <td className="py-3 pr-4 font-mono text-xs">{sub.code ?? "—"}</td>
                        <td className="py-3 pr-4">{classMap.get(sub.class_id) ?? "—"}</td>
                        <td className="py-3 pr-4">
                          {sub.board_id ? (
                            <Badge variant="coral">{boardMap.get(sub.board_id) ?? "Specific"}</Badge>
                          ) : (
                            <Badge variant="blue">All Boards</Badge>
                          )}
                        </td>
                        <td className="py-3 pr-4">
                          <Badge variant={sub.is_active ? "green" : "cream"}>
                            {sub.is_active ? "Active" : "Inactive"}
                          </Badge>
                        </td>
                        <td className="py-3 text-right">
                          <div className="inline-flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                setEditingId(sub.id);
                                setClassId(sub.class_id);
                                setBoardId(sub.board_id ?? "");
                                setName(sub.name);
                                setCode(sub.code ?? "");
                                setIsActive(sub.is_active);
                              }}
                            >
                              <Pencil className="h-3.5 w-3.5" />
                              Edit
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="text-red-600 hover:bg-red-50"
                              onClick={() => void handleDelete(sub.id)}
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
