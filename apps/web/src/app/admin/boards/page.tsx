"use client";

import type { EducationBoard } from "@smartstudy/shared-types";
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

export default function AdminBoardsPage() {
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [authorityType, setAuthorityType] = useState("BISE");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadBoards = useCallback(async () => {
    setLoading(true);
    try {
      setBoards(await adminApi.listBoards());
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBoards();
  }, [loadBoards]);

  const resetForm = () => {
    setEditingId(null);
    setName("");
    setCode("");
    setAuthorityType("BISE");
    setIsActive(true);
  };

  const startEdit = (board: EducationBoard) => {
    setEditingId(board.id);
    setName(board.name);
    setCode(board.code);
    setAuthorityType(board.authority_type);
    setIsActive(board.is_active);
    setSuccess(null);
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setSaving(true);
    try {
      if (editingId) {
        await adminApi.updateBoard(editingId, {
          name,
          code,
          authority_type: authorityType,
          is_active: isActive,
        });
        setSuccess("Education board updated.");
      } else {
        await adminApi.createBoard({
          name,
          code,
          authority_type: authorityType,
          is_active: isActive,
        });
        setSuccess("Education board added.");
      }
      resetForm();
      await loadBoards();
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
      await adminApi.deleteBoard(id);
      setSuccess("Education board deleted.");
      await loadBoards();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">
            Education Boards
          </h1>
          <p className="mt-1 text-sm text-brand-muted">
            Manage configurable Punjab BISE and other education boards.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        <Card>
          <CardHeader>
            <CardTitle>{editingId ? "Edit Board" : "Add New Education Board"}</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-4">
              <div className="space-y-1.5 sm:col-span-2">
                <Label htmlFor="board_name">Board Name</Label>
                <Input
                  id="board_name"
                  placeholder="e.g., BISE Lahore"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="board_code">Code</Label>
                <Input
                  id="board_code"
                  placeholder="e.g., BISE_LHR"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="authority">Authority Type</Label>
                <Input
                  id="authority"
                  placeholder="BISE"
                  value={authorityType}
                  onChange={(e) => setAuthorityType(e.target.value)}
                  required
                />
              </div>

              <div className="flex items-center justify-between sm:col-span-4">
                <label className="flex items-center gap-2 text-sm font-medium text-brand-ink">
                  <input
                    type="checkbox"
                    checked={isActive}
                    onChange={(e) => setIsActive(e.target.checked)}
                    className="h-4 w-4 accent-brand-blue"
                  />
                  Active for student onboarding
                </label>
                <div className="flex gap-2">
                  {editingId ? (
                    <Button type="button" variant="outline" onClick={resetForm}>
                      Cancel
                    </Button>
                  ) : null}
                  <Button type="submit" disabled={saving}>
                    <Plus className="h-4 w-4" />
                    {editingId ? "Save Changes" : "Add Board"}
                  </Button>
                </div>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Configured Boards ({boards.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <Spinner label="Loading boards..." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                    <tr>
                      <th className="py-3 pr-4">Name</th>
                      <th className="py-3 pr-4">Code</th>
                      <th className="py-3 pr-4">Authority</th>
                      <th className="py-3 pr-4">Status</th>
                      <th className="py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-cream-dark/60">
                    {boards.map((board) => (
                      <tr key={board.id}>
                        <td className="py-3 pr-4 font-bold">{board.name}</td>
                        <td className="py-3 pr-4 font-mono text-xs">{board.code}</td>
                        <td className="py-3 pr-4">{board.authority_type}</td>
                        <td className="py-3 pr-4">
                          <Badge variant={board.is_active ? "green" : "cream"}>
                            {board.is_active ? "Active" : "Inactive"}
                          </Badge>
                        </td>
                        <td className="py-3 text-right">
                          <div className="inline-flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => startEdit(board)}
                            >
                              <Pencil className="h-3.5 w-3.5" />
                              Edit
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="text-red-600 hover:bg-red-50"
                              onClick={() => void handleDelete(board.id)}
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
