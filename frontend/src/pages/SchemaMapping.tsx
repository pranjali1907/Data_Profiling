import React, { useState, useEffect, useMemo } from 'react';
import { Network, CheckCircle2, Save, Sliders, Sparkles, ChevronRight } from 'lucide-react';
import { StageStepper } from '../components/StageStepper';
import type { TargetSchemaTemplate, SchemaMappingItem } from '../types';
import { api } from '../services/api';

interface SchemaMappingProps {
  jobId: string | null;
  schemaTemplates: TargetSchemaTemplate[];
  selectedTargetSchemaId: string;
  schemaMappings: SchemaMappingItem[];
  onSaveMapping: (targetSchemaId: string, updatedMappings: SchemaMappingItem[]) => void;
  isLoading: boolean;
  onNavigate?: (stage: string) => void;
}

export const SchemaMapping: React.FC<SchemaMappingProps> = ({
  jobId,
  schemaTemplates,
  selectedTargetSchemaId,
  schemaMappings,
  onSaveMapping,
  isLoading,
  onNavigate = () => {}
}) => {
  const [currentSchemaId, setCurrentSchemaId] = useState<string>(selectedTargetSchemaId);
  const [localMappings, setLocalMappings] = useState<SchemaMappingItem[]>([]);
  const [isAutoMapping, setIsAutoMapping] = useState<boolean>(false);

  useEffect(() => {
    setCurrentSchemaId(selectedTargetSchemaId);
  }, [selectedTargetSchemaId]);

  useEffect(() => {
    setLocalMappings(schemaMappings);
  }, [schemaMappings]);

  const activeTemplate = schemaTemplates.find(t => t.schema_id === currentSchemaId) || schemaTemplates[0];

  const handleSelectTemplate = async (schemaId: string) => {
    setCurrentSchemaId(schemaId);
    if (jobId) {
      try {
        setIsAutoMapping(true);
        const res = await api.autoMapSchema(jobId, schemaId);
        setLocalMappings(res.mappings);
      } catch (err) {
        console.error('Failed to auto-map schema:', err);
      } finally {
        setIsAutoMapping(false);
      }
    }
  };

  const handleFieldChange = (sourceCol: string, newTargetField: string) => {
    setLocalMappings((prev: SchemaMappingItem[]) =>
      prev.map((m: SchemaMappingItem) => {
        if (m.source_column === sourceCol) {
          const isUnmapped = !newTargetField || newTargetField === 'UNMAPPED';
          return {
            ...m,
            target_field: isUnmapped ? null : newTargetField,
            status: isUnmapped ? 'Unmapped' : 'User-Mapped',
            confidence: isUnmapped ? 0.0 : 1.0
          };
        }
        return m;
      })
    );
  };

  const handleSave = () => {
    onSaveMapping(currentSchemaId, localMappings);
  };

  const totalCols = localMappings.length;

  const availableFields = useMemo(() => {
    if (currentSchemaId === 'native') {
      return localMappings.map(m => {
        const norm = m.source_column.toUpperCase().replace(/\s+/g, '_');
        return {
          field_name: norm,
          display_name: m.source_column,
          data_type: 'Native Field',
          is_required: false,
          is_unique: false,
          description: `Direct 1:1 auto-detected field for '${m.source_column}'`
        };
      });
    }
    return activeTemplate?.fields || [];
  }, [currentSchemaId, localMappings, activeTemplate]);

  if (!activeTemplate) return null;

  const mappedCount = localMappings.filter((m: SchemaMappingItem) => m.target_field).length;

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      <StageStepper 
        currentStage="schema" 
        onNavigate={onNavigate} 
        hasAppliedCleansing={true}
        hasSavedSchema={localMappings.length > 0}
      />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-extrabold text-indigo-600 uppercase tracking-wider">
            <Network className="w-4 h-4" /> Stage 3 — Target Schema Mapping
          </div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight mt-1">
            Destination Schema & Field Transformation
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Map classified source dataset columns into target destination tables (Universal Native, Salesforce CRM, Snowflake DW, HubSpot).
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleSave}
            disabled={isLoading || isAutoMapping}
            className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white px-5 py-2.5 rounded-xl font-bold text-xs shadow-md transition-all disabled:opacity-50 cursor-pointer"
          >
            <Save className="w-4 h-4" />
            {isLoading ? 'Saving Mappings...' : isAutoMapping ? 'Mapping Fields...' : 'Save & Advance to Stage 4 Gate'}
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Target Schema Selector */}
      <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <label className="text-xs font-extrabold uppercase text-slate-500 tracking-wider flex items-center gap-2">
            <Sliders className="w-4 h-4 text-indigo-600" /> Select Target Destination Schema
          </label>
          <span className="text-xs font-bold text-slate-600 bg-slate-100 px-3 py-1 rounded-full">
            {mappedCount} of {totalCols} columns mapped
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {schemaTemplates.map((template: TargetSchemaTemplate) => {
            const selected = template.schema_id === currentSchemaId;
            const fieldsCount = template.schema_id === 'native' ? totalCols : template.fields.length;
            return (
              <div
                key={template.schema_id}
                onClick={() => handleSelectTemplate(template.schema_id)}
                className={`cursor-pointer p-4 rounded-xl border-2 transition-all space-y-2 flex flex-col justify-between ${
                  selected 
                    ? 'border-indigo-600 bg-indigo-50/40 shadow-sm ring-1 ring-indigo-500/20' 
                    : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/50'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-black text-slate-800">{template.schema_name}</h4>
                    {selected && <CheckCircle2 className="w-4 h-4 text-indigo-600 shrink-0" />}
                  </div>
                  <p className="text-[11px] text-slate-500 leading-tight mt-1">{template.description}</p>
                </div>
                <div className="text-[10px] font-bold text-slate-400 pt-2 border-t border-slate-100/60">
                  {fieldsCount} Target Fields Defined
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Field Mapping Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-extrabold text-slate-800 tracking-tight flex items-center gap-2">
            Source to Target Field Mapping Table
            {isAutoMapping && (
              <span className="flex items-center gap-1 text-[11px] font-bold text-indigo-600 bg-indigo-50 px-2.5 py-0.5 rounded-full">
                <Sparkles className="w-3 h-3 animate-spin" /> Auto-mapping fields...
              </span>
            )}
          </h3>
        </div>

        <div className="overflow-x-auto border border-slate-100 rounded-lg">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 font-bold text-slate-500 text-left uppercase tracking-wider">
              <tr>
                <th className="px-4 py-3">Source Dataset Column</th>
                <th className="px-4 py-3">Target Field Name</th>
                <th className="px-4 py-3">Mapping Status</th>
                <th className="px-4 py-3">Confidence</th>
                <th className="px-4 py-3">Transformation Rule</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-100 font-medium text-slate-700">
              {localMappings.map((m: SchemaMappingItem, idx: number) => {
                return (
                  <tr key={idx} className="hover:bg-slate-50/50">
                    <td className="px-4 py-3 font-extrabold text-slate-800">{m.source_column}</td>
                    <td className="px-4 py-3">
                      <select
                        value={m.target_field || 'UNMAPPED'}
                        onChange={(e) => handleFieldChange(m.source_column, e.target.value)}
                        className="bg-slate-50 border border-slate-200 text-slate-800 font-semibold text-xs rounded-lg px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-indigo-500 max-w-xs"
                      >
                        <option value="UNMAPPED">— Ignore / Unmapped —</option>
                        {availableFields.map(f => (
                          <option key={f.field_name} value={f.field_name}>
                            {f.field_name} ({f.display_name}) {f.is_required ? '*' : ''}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`px-2.5 py-1 rounded text-[10px] font-extrabold border ${
                        m.status === 'Auto-Mapped'
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                          : m.status === 'User-Mapped'
                            ? 'bg-indigo-50 text-indigo-700 border-indigo-200'
                            : 'bg-slate-100 text-slate-500 border-slate-200'
                      }`}>
                        {m.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-bold text-slate-800">
                      {Math.round(m.confidence * 100)}%
                    </td>
                    <td className="px-4 py-3 font-mono text-[11px] text-slate-500">
                      {m.transformation_rule}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
export default SchemaMapping;
