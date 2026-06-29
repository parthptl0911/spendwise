import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Plus, Trash2, Users, Copy, Check } from 'lucide-react'
import userService from '@/services/userService'
import adminService from '@/services/adminService'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Badge } from '@/components/ui/Badge'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'
import { Table, Thead, Tbody, Tr, Th, Td } from '@/components/ui/Table'
import { Modal } from '@/components/ui/Modal'
import { Spinner } from '@/components/ui/Spinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { formatDateTime } from '@/lib/utils'
import toast from 'react-hot-toast'

const inviteSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  temporary_username: z
    .string()
    .min(3, 'Username must be at least 3 characters')
    .max(50, 'Username must be at most 50 characters'),
  role: z.enum(['USER', 'MANAGER', 'ADMIN'], {
    required_error: 'Role is required',
  }),
})

const ROLE_OPTIONS = [
  { value: 'USER', label: 'User' },
  { value: 'MANAGER', label: 'Manager' },
  { value: 'ADMIN', label: 'Admin' },
]

export default function UsersPage() {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [deleteModal, setDeleteModal] = useState({ open: false, user: null })
  const [deleting, setDeleting] = useState(false)
  const [inviteModal, setInviteModal] = useState(false)
  const [inviteResult, setInviteResult] = useState(null)
  const [copied, setCopied] = useState(false)

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(inviteSchema),
    defaultValues: { email: '', temporary_username: '', role: 'USER' },
  })

  const fetchUsers = async () => {
    setLoading(true)
    try {
      const data = await userService.listUsers()
      setUsers(Array.isArray(data) ? data : data?.items || [])
    } catch {
      // handled
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchUsers()
  }, [])

  const handleDelete = async () => {
    if (!deleteModal.user) return
    setDeleting(true)
    try {
      await userService.deleteUser(deleteModal.user.id)
      toast.success(`User "${deleteModal.user.username}" deleted.`)
      setDeleteModal({ open: false, user: null })
      fetchUsers()
    } catch {
      // handled
    } finally {
      setDeleting(false)
    }
  }

  const handleInvite = async (values) => {
    try {
      const result = await adminService.createInvitation(values)
      setInviteResult(result)
      toast.success('Invitation created successfully.')
    } catch {
      // handled
    }
  }

  const handleCopy = async () => {
    if (!inviteResult?.invitation_link) return
    await navigator.clipboard.writeText(inviteResult.invitation_link)
    setCopied(true)
    toast.success('Link copied to clipboard.')
    setTimeout(() => setCopied(false), 2000)
  }

  const closeInviteModal = () => {
    setInviteModal(false)
    setInviteResult(null)
    reset()
    setCopied(false)
  }

  return (
    <div className="space-y-5 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Users</h1>
          <p className="text-sm text-gray-500 mt-0.5">Manage system users and invitations</p>
        </div>
        <Button variant="primary" size="sm" onClick={() => setInviteModal(true)}>
          <Plus className="w-4 h-4" />
          Invite User
        </Button>
      </div>

      {/* Users Table */}
      <Card>
        <CardHeader title={`Users ${users.length > 0 ? `(${users.length})` : ''}`} />
        <CardBody className="p-0">
          {loading ? (
            <Spinner center />
          ) : users.length === 0 ? (
            <EmptyState
              icon={<Users className="w-6 h-6" />}
              title="No users found"
              description="Invite a new user to get started."
              actionLabel="Invite User"
              onAction={() => setInviteModal(true)}
            />
          ) : (
            <Table>
              <Thead>
                <Tr>
                  <Th>User</Th>
                  <Th>Email</Th>
                  <Th>Role</Th>
                  <Th>Status</Th>
                  <Th>Joined</Th>
                  <Th className="text-right">Actions</Th>
                </Tr>
              </Thead>
              <Tbody>
                {users.map((user) => (
                  <Tr key={user.id}>
                    <Td>
                      <div className="flex items-center gap-3">
                        <div className="flex items-center justify-center w-8 h-8 rounded-full bg-primary-100 text-primary-600 text-xs font-bold flex-shrink-0">
                          {(user.full_name || user.username || '?')[0].toUpperCase()}
                        </div>
                        <div>
                          <p className="font-medium text-gray-900">{user.username}</p>
                          {user.full_name && (
                            <p className="text-xs text-gray-400">{user.full_name}</p>
                          )}
                        </div>
                      </div>
                    </Td>
                    <Td className="text-gray-600">{user.email || '–'}</Td>
                    <Td>
                      <Badge type="role" value={user.role} />
                    </Td>
                    <Td>
                      <Badge
                        type={user.is_active !== false ? 'green' : 'gray'}
                        value={user.is_active !== false ? 'Active' : 'Inactive'}
                      />
                    </Td>
                    <Td className="text-gray-500 text-xs">
                      {formatDateTime(user.created_at)}
                    </Td>
                    <Td>
                      <div className="flex items-center gap-2 justify-end">
                        <button
                          onClick={() => setDeleteModal({ open: true, user })}
                          className="p-1.5 rounded-lg text-gray-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                          title="Delete user"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </Td>
                  </Tr>
                ))}
              </Tbody>
            </Table>
          )}
        </CardBody>
      </Card>

      {/* Invite Modal */}
      <Modal
        isOpen={inviteModal}
        onClose={closeInviteModal}
        title="Invite New User"
        size="md"
      >
        {!inviteResult ? (
          <form onSubmit={handleSubmit(handleInvite)} noValidate className="space-y-4">
            <Input
              label="Email"
              type="email"
              placeholder="user@example.com"
              error={errors.email?.message}
              required
              {...register('email')}
            />
            <Input
              label="Temporary Username"
              placeholder="Choose a username for the user"
              error={errors.temporary_username?.message}
              required
              helperText="User can change this after registration"
              {...register('temporary_username')}
            />
            <Select
              label="Role"
              options={ROLE_OPTIONS}
              error={errors.role?.message}
              required
              {...register('role')}
            />
            <div className="flex items-center justify-end gap-3 pt-2">
              <Button type="button" variant="secondary" size="sm" onClick={closeInviteModal}>
                Cancel
              </Button>
              <Button type="submit" variant="primary" size="sm" loading={isSubmitting}>
                Send Invitation
              </Button>
            </div>
          </form>
        ) : (
          <div className="space-y-4">
            <div className="flex items-start gap-3 p-4 bg-emerald-50 rounded-lg border border-emerald-200">
              <Check className="w-5 h-5 text-emerald-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-emerald-800">Invitation created!</p>
                <p className="text-xs text-emerald-600 mt-0.5">
                  Share this link with {inviteResult.email}
                </p>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Invitation Link
              </label>
              <div className="flex items-center gap-2">
                <input
                  type="text"
                  readOnly
                  value={inviteResult.invitation_link || ''}
                  className="flex-1 min-w-0 rounded-lg border border-gray-300 bg-gray-50 px-3 py-2 text-xs text-gray-600 font-mono"
                />
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={handleCopy}
                >
                  {copied ? <Check className="w-4 h-4 text-emerald-600" /> : <Copy className="w-4 h-4" />}
                </Button>
              </div>
              <p className="text-xs text-gray-400 mt-1">
                Expires: {inviteResult.expires_at
                  ? new Date(inviteResult.expires_at).toLocaleString()
                  : 'N/A'}
              </p>
            </div>

            <div className="flex justify-end">
              <Button type="button" variant="primary" size="sm" onClick={closeInviteModal}>
                Done
              </Button>
            </div>
          </div>
        )}
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={deleteModal.open}
        onClose={() => setDeleteModal({ open: false, user: null })}
        title="Delete User"
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-sm text-gray-600">
            Are you sure you want to delete user{' '}
            <span className="font-semibold text-gray-900">
              "{deleteModal.user?.username}"
            </span>
            ? This action cannot be undone.
          </p>
          <div className="flex items-center gap-3 justify-end">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setDeleteModal({ open: false, user: null })}
            >
              Cancel
            </Button>
            <Button variant="danger" size="sm" loading={deleting} onClick={handleDelete}>
              Delete
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
