import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { CheckCircle, XCircle, CheckSquare } from 'lucide-react'
import approvalService from '@/services/approvalService'
import { Button } from '@/components/ui/Button'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'
import { Table, Thead, Tbody, Tr, Th, Td } from '@/components/ui/Table'
import { Modal } from '@/components/ui/Modal'
import { Spinner } from '@/components/ui/Spinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { Badge } from '@/components/ui/Badge'
import { formatCurrency, formatDate } from '@/lib/utils'
import toast from 'react-hot-toast'

const rejectSchema = z.object({
  rejection_reason: z
    .string()
    .min(10, 'Rejection reason must be at least 10 characters')
    .max(500, 'Rejection reason must be at most 500 characters'),
})

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState([])
  const [loading, setLoading] = useState(true)
  const [processingId, setProcessingId] = useState(null)

  // Reject modal
  const [rejectModal, setRejectModal] = useState({ open: false, approval: null })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(rejectSchema),
  })

  const fetchApprovals = async () => {
    setLoading(true)
    try {
      const data = await approvalService.getPendingApprovals()
      setApprovals(Array.isArray(data) ? data : data?.items || [])
    } catch {
      // handled
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchApprovals()
  }, [])

  const handleApprove = async (approval) => {
    setProcessingId(approval.id)
    try {
      await approvalService.processApproval(approval.id, { status: 'APPROVED' })
      toast.success(`Expense "${approval.expense?.title || 'expense'}" approved.`)
      fetchApprovals()
    } catch {
      // handled
    } finally {
      setProcessingId(null)
    }
  }

  const openRejectModal = (approval) => {
    reset({ rejection_reason: '' })
    setRejectModal({ open: true, approval })
  }

  const handleReject = async (values) => {
    const approval = rejectModal.approval
    try {
      await approvalService.processApproval(approval.id, {
        status: 'REJECTED',
        rejection_reason: values.rejection_reason,
      })
      toast.success(`Expense rejected.`)
      setRejectModal({ open: false, approval: null })
      fetchApprovals()
    } catch {
      // handled
    }
  }

  const pending = approvals.filter((a) => a.status === 'PENDING')
  const processed = approvals.filter((a) => a.status !== 'PENDING')

  return (
    <div className="space-y-5 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Approvals</h1>
        <p className="text-sm text-gray-500 mt-0.5">
          Review and process expense approval requests
        </p>
      </div>

      {/* Pending Approvals */}
      <Card>
        <CardHeader
          title={`Pending Approvals ${pending.length > 0 ? `(${pending.length})` : ''}`}
        />
        <CardBody className="p-0">
          {loading ? (
            <Spinner center />
          ) : pending.length === 0 ? (
            <EmptyState
              icon={<CheckSquare className="w-6 h-6" />}
              title="No pending approvals"
              description="All caught up! No expenses awaiting review."
            />
          ) : (
            <Table>
              <Thead>
                <Tr>
                  <Th>Expense</Th>
                  <Th>Submitted By</Th>
                  <Th>Amount</Th>
                  <Th>Date</Th>
                  <Th>Status</Th>
                  <Th className="text-right">Actions</Th>
                </Tr>
              </Thead>
              <Tbody>
                {pending.map((approval) => (
                  <Tr key={approval.id}>
                    <Td>
                      <div>
                        <p className="font-medium text-gray-900">
                          {approval.expense?.title || `Expense #${approval.expense_id}`}
                        </p>
                        {approval.expense?.description && (
                          <p className="text-xs text-gray-400 truncate max-w-xs">
                            {approval.expense.description}
                          </p>
                        )}
                      </div>
                    </Td>
                    <Td className="text-gray-600">
                      {approval.expense?.user?.username ||
                        approval.submitted_by ||
                        approval.user?.username ||
                        '–'}
                    </Td>
                    <Td className="font-semibold text-gray-900">
                      {formatCurrency(approval.expense?.amount || approval.amount)}
                    </Td>
                    <Td className="text-gray-500">
                      {formatDate(
                        approval.expense?.expense_date ||
                          approval.created_at ||
                          approval.submitted_at
                      )}
                    </Td>
                    <Td>
                      <Badge type="approval-status" value={approval.status} />
                    </Td>
                    <Td>
                      <div className="flex items-center gap-2 justify-end">
                        <Button
                          variant="success"
                          size="xs"
                          loading={processingId === approval.id}
                          onClick={() => handleApprove(approval)}
                        >
                          <CheckCircle className="w-3.5 h-3.5" />
                          Approve
                        </Button>
                        <Button
                          variant="danger"
                          size="xs"
                          onClick={() => openRejectModal(approval)}
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          Reject
                        </Button>
                      </div>
                    </Td>
                  </Tr>
                ))}
              </Tbody>
            </Table>
          )}
        </CardBody>
      </Card>

      {/* Processed Approvals */}
      {processed.length > 0 && (
        <Card>
          <CardHeader title={`Recently Processed (${processed.length})`} />
          <CardBody className="p-0">
            <Table>
              <Thead>
                <Tr>
                  <Th>Expense</Th>
                  <Th>Submitted By</Th>
                  <Th>Amount</Th>
                  <Th>Status</Th>
                  <Th>Reason</Th>
                </Tr>
              </Thead>
              <Tbody>
                {processed.map((approval) => (
                  <Tr key={approval.id}>
                    <Td className="font-medium text-gray-900">
                      {approval.expense?.title || `Expense #${approval.expense_id}`}
                    </Td>
                    <Td className="text-gray-600">
                      {approval.expense?.user?.username || approval.submitted_by || '–'}
                    </Td>
                    <Td className="font-semibold text-gray-900">
                      {formatCurrency(approval.expense?.amount || approval.amount)}
                    </Td>
                    <Td>
                      <Badge type="approval-status" value={approval.status} />
                    </Td>
                    <Td className="text-gray-500 text-xs max-w-xs truncate">
                      {approval.rejection_reason || '–'}
                    </Td>
                  </Tr>
                ))}
              </Tbody>
            </Table>
          </CardBody>
        </Card>
      )}

      {/* Reject Modal */}
      <Modal
        isOpen={rejectModal.open}
        onClose={() => setRejectModal({ open: false, approval: null })}
        title="Reject Expense"
        size="md"
      >
        <form onSubmit={handleSubmit(handleReject)} noValidate className="space-y-4">
          <div>
            <p className="text-sm text-gray-600 mb-3">
              Rejecting:{' '}
              <span className="font-semibold text-gray-900">
                "{rejectModal.approval?.expense?.title || 'this expense'}"
              </span>
            </p>
            <div className="flex flex-col gap-1">
              <label className="block text-sm font-medium text-gray-700">
                Rejection Reason <span className="text-red-500">*</span>
              </label>
              <textarea
                placeholder="Please provide a clear reason for rejecting this expense (min 10 characters)..."
                className={`block w-full rounded-lg border px-3 py-2 text-sm text-gray-900 shadow-sm resize-none focus:outline-none focus:ring-2 focus:ring-primary-500 placeholder:text-gray-400 ${
                  errors.rejection_reason
                    ? 'border-red-400 focus:ring-red-400'
                    : 'border-gray-300'
                }`}
                rows={4}
                {...register('rejection_reason')}
              />
              {errors.rejection_reason && (
                <p className="text-xs text-red-500">{errors.rejection_reason.message}</p>
              )}
            </div>
          </div>

          <div className="flex items-center justify-end gap-3">
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => setRejectModal({ open: false, approval: null })}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="danger"
              size="sm"
              loading={isSubmitting}
            >
              Confirm Rejection
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
