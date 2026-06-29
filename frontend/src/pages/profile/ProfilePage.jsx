import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Clock, Monitor } from 'lucide-react'
import userService from '@/services/userService'
import { useAuth } from '@/hooks/useAuth'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Card, CardHeader, CardBody, CardFooter } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Table, Thead, Tbody, Tr, Th, Td } from '@/components/ui/Table'
import { Spinner } from '@/components/ui/Spinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { getInitials, formatDateTime } from '@/lib/utils'
import toast from 'react-hot-toast'

const profileSchema = z
  .object({
    username: z
      .string()
      .min(3, 'Username must be at least 3 characters')
      .max(50, 'Username must be at most 50 characters'),
    full_name: z.string().optional(),
    new_password: z.string().optional(),
    confirm_password: z.string().optional(),
  })
  .refine(
    (data) => {
      if (data.new_password && data.new_password.length > 0) {
        return data.new_password.length >= 8
      }
      return true
    },
    { message: 'Password must be at least 8 characters', path: ['new_password'] }
  )
  .refine(
    (data) => {
      if (data.new_password && data.new_password.length > 0) {
        return data.new_password === data.confirm_password
      }
      return true
    },
    { message: 'Passwords do not match', path: ['confirm_password'] }
  )

export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const [loginHistory, setLoginHistory] = useState([])
  const [historyLoading, setHistoryLoading] = useState(true)
  const [showNewPassword, setShowNewPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      username: user?.username || '',
      full_name: user?.full_name || '',
      new_password: '',
      confirm_password: '',
    },
  })

  useEffect(() => {
    if (user) {
      reset({
        username: user.username || '',
        full_name: user.full_name || '',
        new_password: '',
        confirm_password: '',
      })
    }
  }, [user, reset])

  useEffect(() => {
    const fetchHistory = async () => {
      setHistoryLoading(true)
      try {
        const data = await userService.getLoginHistory()
        setLoginHistory(Array.isArray(data) ? data : [])
      } catch {
        // handled
      } finally {
        setHistoryLoading(false)
      }
    }
    fetchHistory()
  }, [])

  const onSubmit = async (values) => {
    try {
      const payload = {
        username: values.username,
        full_name: values.full_name || undefined,
      }
      if (values.new_password && values.new_password.length > 0) {
        payload.password = values.new_password
      }
      await userService.updateProfile(payload)
      await refreshUser()
      toast.success('Profile updated successfully.')
      reset({ ...values, new_password: '', confirm_password: '' })
    } catch {
      // handled
    }
  }

  return (
    <div className="space-y-6 animate-fade-in max-w-3xl">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Profile</h1>
        <p className="text-sm text-gray-500 mt-0.5">Manage your account information</p>
      </div>

      {/* Avatar + Info card */}
      <Card>
        <CardBody>
          <div className="flex items-center gap-5">
            <div className="flex items-center justify-center w-20 h-20 rounded-full bg-primary-600 text-white text-2xl font-bold flex-shrink-0">
              {getInitials(user?.full_name || user?.username || '?')}
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-3">
                <h2 className="text-xl font-bold text-gray-900">
                  {user?.full_name || user?.username}
                </h2>
                <Badge type="role" value={user?.role} />
              </div>
              <p className="text-sm text-gray-500">{user?.email}</p>
              <p className="text-xs text-gray-400">
                Member since{' '}
                {user?.created_at
                  ? new Date(user.created_at).toLocaleDateString('en-IN', {
                      month: 'long',
                      year: 'numeric',
                    })
                  : 'N/A'}
              </p>
            </div>
          </div>
        </CardBody>
      </Card>

      {/* Edit Profile Form */}
      <Card>
        <CardHeader title="Edit Profile" />
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <CardBody className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label="Username"
                placeholder="Username"
                error={errors.username?.message}
                required
                {...register('username')}
              />
              <Input
                label="Full Name"
                placeholder="Your full name"
                {...register('full_name')}
              />
            </div>

            <div className="border-t border-gray-100 pt-4">
              <h3 className="text-sm font-semibold text-gray-700 mb-3">
                Change Password
                <span className="text-xs font-normal text-gray-400 ml-2">(leave blank to keep current)</span>
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  label="New Password"
                  type={showNewPassword ? 'text' : 'password'}
                  placeholder="New password"
                  rightIcon={
                    <button
                      type="button"
                      onClick={() => setShowNewPassword((v) => !v)}
                      className="pointer-events-auto text-gray-400 hover:text-gray-600"
                      tabIndex={-1}
                    >
                      {showNewPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  }
                  error={errors.new_password?.message}
                  helperText="Minimum 8 characters"
                  {...register('new_password')}
                />
                <Input
                  label="Confirm Password"
                  type={showConfirmPassword ? 'text' : 'password'}
                  placeholder="Repeat new password"
                  rightIcon={
                    <button
                      type="button"
                      onClick={() => setShowConfirmPassword((v) => !v)}
                      className="pointer-events-auto text-gray-400 hover:text-gray-600"
                      tabIndex={-1}
                    >
                      {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  }
                  error={errors.confirm_password?.message}
                  {...register('confirm_password')}
                />
              </div>
            </div>
          </CardBody>

          <CardFooter className="flex justify-end">
            <Button type="submit" variant="primary" size="md" loading={isSubmitting}>
              {isSubmitting ? 'Saving...' : 'Save Changes'}
            </Button>
          </CardFooter>
        </form>
      </Card>

      {/* Login History */}
      <Card>
        <CardHeader title="Login History" />
        <CardBody className="p-0">
          {historyLoading ? (
            <Spinner center />
          ) : loginHistory.length === 0 ? (
            <EmptyState
              icon={<Clock className="w-5 h-5" />}
              title="No login history"
              description="Your recent login activity will appear here."
            />
          ) : (
            <Table>
              <Thead>
                <Tr>
                  <Th>Time</Th>
                  <Th>IP Address</Th>
                  <Th>Device / Browser</Th>
                  <Th>Status</Th>
                </Tr>
              </Thead>
              <Tbody>
                {loginHistory.slice(0, 20).map((entry, i) => (
                  <Tr key={i}>
                    <Td className="text-gray-600 text-xs">
                      {formatDateTime(entry.login_at || entry.timestamp || entry.created_at)}
                    </Td>
                    <Td className="text-gray-600 font-mono text-xs">
                      {entry.ip_address || entry.ip || '–'}
                    </Td>
                    <Td>
                      <div className="flex items-center gap-2">
                        <Monitor className="w-3.5 h-3.5 text-gray-400" />
                        <span className="text-xs text-gray-600 truncate max-w-xs">
                          {entry.user_agent || entry.browser || entry.device || '–'}
                        </span>
                      </div>
                    </Td>
                    <Td>
                      <Badge
                        type={entry.success !== false ? 'green' : 'red'}
                        value={entry.success !== false ? 'Success' : 'Failed'}
                        size="sm"
                      />
                    </Td>
                  </Tr>
                ))}
              </Tbody>
            </Table>
          )}
        </CardBody>
      </Card>
    </div>
  )
}
