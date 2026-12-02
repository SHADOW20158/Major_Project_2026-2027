import { buildModule } from "@nomicfoundation/hardhat-ignition/modules";

const IntegrityLogModule = buildModule("IntegrityLogModule", (m) => {
  const integrityLog = m.contract("IntegrityLog");
  return { integrityLog };
});

export default IntegrityLogModule;
